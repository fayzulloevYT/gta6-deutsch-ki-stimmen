"""VoxCPM2 mit vielen Saetzen gleichzeitig (links aufgefuellt, RoPE ist relativ, daher gleichwertig zu einzeln)."""
import torch, torch.nn.functional as F
from voxcpm import VoxCPM
from voxcpm.modules.minicpm4.model import apply_rotary_pos_emb

def _schicht(l, x, pos, mask, cache):
    a = l.self_attn; h = l.input_layernorm(x); B, Q, _ = h.shape
    q = a.q_proj(h).view(B, Q, a.num_heads, a.head_dim).transpose(1, 2)
    k = a.k_proj(h).view(B, Q, a.num_key_value_heads, a.head_dim).transpose(1, 2)
    v = a.v_proj(h).view(B, Q, a.num_key_value_heads, a.head_dim).transpose(1, 2)
    if pos is not None: q, k = apply_rotary_pos_emb(q, k, *pos)
    K, W, n = cache
    K[:, :, n:n+Q] = k; W[:, :, n:n+Q] = v
    o = F.scaled_dot_product_attention(q.contiguous(), K[:, :, :n+Q], W[:, :, :n+Q], attn_mask=mask, enable_gqa=True)
    s = l.scale_depth / l.num_hidden_layers ** .5 if l.use_mup else 1.
    x = x + a.o_proj(o.transpose(1, 2).reshape(B, Q, -1)) * s
    return x + l.mlp(l.post_attention_layernorm(x)) * s

class LM:
    def __init__(s, m, B, L, dev, dt):
        a = m.layers[0].self_attn; s.m = m; s.n = 0
        s.c = [[torch.zeros(B, a.num_key_value_heads, L, a.head_dim, device=dev, dtype=dt) for _ in 'kv'] for _ in m.layers]
    def __call__(s, x, gueltig):  # gueltig: [B, bisher+Q]
        Q = x.size(1); n = s.n
        mask = gueltig[:, None, None, :n+Q].expand(-1, 1, Q, -1)
        if Q > 1:
            mask = mask & torch.ones(Q, n+Q, dtype=torch.bool, device=x.device).tril(n)
            mask = mask | torch.eye(Q, n+Q, dtype=torch.bool, device=x.device)  # Fuellplaetze sehen sich selbst, sonst NaN
        pos = s.m.rope_emb(torch.arange(n, n+Q, device=x.device)) if s.m.rope_emb is not None else None
        for l, (K, W) in zip(s.m.layers, s.c): x = _schicht(l, x, pos, mask, (K, W, n))
        s.n += Q
        return s.m.norm(x)

@torch.inference_mode()
def sprich(T, texte, refs, schritte=10, cfg=2.0, faktor=6.0, nach=0):
    """texte: Liste, refs: Liste der ref_audio_feat je Satz -> Liste Wellen (cpu), Liste ob sauber beendet"""
    dev, dt, P, D = T.device, T._dtype(), T.patch_size, T.audio_vae.latent_dim
    teile, grenze = [], []
    for t, r in zip(texte, refs):
        tok = torch.LongTensor(T.text_tokenizer(t) + [T.audio_start_token]); grenze.append(int(len(tok) * faktor + 10 + nach))
        a, b, c, d = T._make_ref_prefix(r, torch.device('cpu')) if r is not None else (torch.zeros(0), torch.zeros(0, P, D), torch.zeros(0, dtype=torch.int32), torch.zeros(0, dtype=torch.int32)); n = len(tok)  # ohne Vorlage: Stimme frei entworfen
        teile.append((torch.cat([a.long(), tok]), torch.cat([b, torch.zeros(n, P, D)]), torch.cat([c, torch.ones(n, dtype=torch.int32)]), torch.cat([d, torch.zeros(n, dtype=torch.int32)])))
    B, L, N = len(texte), max(len(x[0]) for x in teile), max(grenze)
    pad = lambda i: torch.stack([F.pad(x[i], (*[0, 0] * (x[i].dim()-1), L-len(x[i]), 0)) for x in teile]).to(dev)
    text, feat, tm, am = pad(0), pad(1).to(dt), pad(2).to(dt).unsqueeze(-1), pad(3).to(dt).unsqueeze(-1)
    ok = torch.ones(B, L + N + 1, dtype=torch.bool, device=dev)
    for i, x in enumerate(teile): ok[i, :L-len(x[0])] = False
    fe = T.enc_to_lm_proj(T.feat_encoder(feat))
    sc = T.config.lm_config.scale_emb if T.config.lm_config.use_mup else 1.
    A, R = LM(T.base_lm, B, L+N+1, dev, dt), LM(T.residual_lm, B, L+N+1, dev, dt)
    e = A(tm * T.base_lm.embed_tokens(text) * sc + am * fe, ok)
    e = T.fsq_layer(e) * am + e * tm
    h = e[:, -1]; g = R(T.fusion_concat_proj(torch.cat((e, am * fe), -1)), ok)[:, -1]
    cond = feat[:, -1]; z = torch.zeros(B, N, P, D, device=dev); zeile = torch.arange(B, device=dev); ende_alle = torch.zeros(B, dtype=torch.long, device=dev); grenze_t = torch.tensor(grenze, device=dev); ende = torch.zeros(B, dtype=torch.long, device=dev)
    for i in range(N):
        p = T.feat_decoder(mu=torch.cat((T.lm_to_dit_proj(h), T.res_to_dit_proj(g)), -1), patch_size=P, cond=cond.transpose(1, 2).contiguous(), n_timesteps=schritte, cfg_value=cfg).transpose(1, 2)
        z[zeile, i] = p.float(); cond = p
        stop = (T.stop_head(T.stop_actn(T.stop_proj(h))).argmax(-1) == 1) & (i > 2)
        ende = torch.where((ende == 0) & (stop | (i + 1 >= grenze_t)), torch.where(stop, min(i + 1 + nach, N), -(i + 1)), ende)
        offen = (ende == 0) | (ende > i + 1); m = int(offen.sum())
        if m <= .85 * len(zeile):       # fertige Saetze aus dem Stapel nehmen, statt sie weiterzurechnen
            ende_alle[zeile] = ende
            if m == 0: break
            zeile, ende, grenze_t, ok, p, cond = (x[offen] for x in (zeile, ende, grenze_t, ok, p, cond))
            for lm in (A, R): lm.c = [[x[offen] for x in kv] for kv in lm.c]
            h, g = h[offen], g[offen]
        c = T.enc_to_lm_proj(T.feat_encoder(p.unsqueeze(1)))
        h = T.fsq_layer(A(c, ok))[:, 0]
        g = R(T.fusion_concat_proj(torch.cat((h, c[:, 0]), -1)).unsqueeze(1), ok)[:, 0]
    ende_alle[zeile] = ende; aus = []; E = ende_alle.tolist()
    for i in range(B):
        x = z[i, :abs(E[i])].reshape(-1, D).T.unsqueeze(0)
        aus.append(T.audio_vae.decode(x).squeeze().float().cpu())
    return aus, [x > 0 for x in E]
