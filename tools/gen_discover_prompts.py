"""Generate missing Découvrir prompt clips with edge-tts into audio_out/."""
import json, asyncio, os, sys, time
from pathlib import Path

try:
    import edge_tts
except ImportError:
    sys.exit("edge_tts missing")

ROOT = Path(__file__).resolve().parent
# Prefer existing audio_out from previous runs
CANDIDATES = [
    Path("/workspace/appli-enfant/tools/audio_out"),
    ROOT / "audio_out",
    Path("/tmp/ht-audio-out"),
]
OUT = next((p for p in CANDIDATES if p.exists()), CANDIDATES[1])
OUT.mkdir(parents=True, exist_ok=True)

todo = json.load(open(os.environ.get("TODO", str(ROOT / "discover_prompts_todo.json"))))
missing = json.load(open(os.environ.get("MISSING", str(ROOT / "discover_prompts_missing.json"))))
# only generate listed missing that we have text for
need = []
for k in missing:
    if k not in todo:
        continue
    dest = OUT / k
    if dest.exists() and dest.stat().st_size > 1000:
        continue
    need.append(k)
print(f"out={OUT} missing={len(missing)} to_generate={len(need)}", flush=True)

sem = asyncio.Semaphore(int(os.environ.get("CONC", "8")))
done = 0
failed = []
errs = []

async def one(k):
    global done
    text, lang = todo[k]
    voice, rate = ("fr-FR-DeniseNeural", "-10%") if lang.startswith("fr") else ("en-US-AnaNeural", "-15%")
    dest = OUT / k
    async with sem:
        for attempt in range(5):
            try:
                tmp = dest.with_suffix(dest.suffix + ".part")
                await edge_tts.Communicate(text, voice, rate=rate).save(str(tmp))
                if tmp.stat().st_size < 1000:
                    raise RuntimeError("tiny file")
                tmp.replace(dest)
                break
            except Exception as e:
                errs.append(repr(e)[:120])
                if len(errs) % 25 == 1:
                    print("ERR", k, repr(e)[:160], flush=True)
                await asyncio.sleep(2 + attempt * 3)
        else:
            failed.append(k)
    done += 1
    if done % 100 == 0:
        print(time.strftime("%H:%M:%S"), "done", done, "/", len(need), "failed", len(failed), flush=True)

async def main():
    if not need:
        print("nothing to generate")
        return
    await asyncio.gather(*(one(k) for k in need))

asyncio.run(main())
print("finished; generated_ok", done - len(failed), "failed", len(failed), failed[:20], flush=True)
json.dump(failed, open(os.environ.get("FAILED", str(ROOT / "discover_prompts_gen_failed.json")), "w"))
