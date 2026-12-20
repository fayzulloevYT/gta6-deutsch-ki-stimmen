"""HIER ANPASSEN: alle Ordner an einer Stelle. Modelle laedt Hugging Face beim ersten Start von selbst herunter."""
VODKA='C:/Spiele/GTA6/VODKA'                    # Ordner mit vodka.exe
STIMMEN_MOD=VODKA+'/layer'                      # VoiceLayer-Mod, enthaelt orig_levels.tsv
RUSSISCHES_PAKET='C:/Spiele/ruvoice/layer'      # entpackte russische Sprachmod: gta6-ru.pack + orig_levels.tsv
def modell(name,nur=None):
    from huggingface_hub import snapshot_download
    return snapshot_download(name,allow_patterns=nur)
