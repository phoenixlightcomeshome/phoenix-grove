# ACE-Step Engine — kept with the Grove Studio app

This folder holds the song-making engine for the Grove Studio app
(`docs/grove-studio.html`), so the app can generate songs with a real AI
singing voice for free. It lives in the same repo as the app, so it is kept
with the app and backed up with it.

## What is in here

- `grove_vocal_engine.py` — our Grove-tailored wrapper around ACE-Step 1.5
  (turbo). It builds the song request (F minor, 96 or 125 BPM, Jesse's Voice
  Standard, "Home, not circus"), routes it to a free cloud GPU or a local
  ACE-Step server, runs our singing gates (tremor check, voice health,
  -14.3 LUFS), and serves the Grove Studio app at
  http://127.0.0.1:7865/api/generate. Run: `python grove_vocal_engine.py --serve`.
- `grove_vocal_pipeline.py` — Marlow's pipeline module (VocalRequest ->
  ACE-Step vocal -> soften_am_tremor -> voice_health_report -> WAV + MP3 +
  health JSON). It refuses to run on a machine with no GPU and tells you to
  use a GPU/cloud host and bring the WAV back home.
- `song_singing_tools.py` — Gemini's singing tools (voice-health report,
  AM tremor softener, vocal tilt + forest air, human-singing benchmarks).
  Used by the engine and by the local clip builders.

## Where the ACE-Step code itself lives

The ACE-Step 1.5 code is NOT stored in this folder. A copy of the code into
this repo failed a safety check (a cloned repo can run code during ordinary
processing, so it cannot be placed in a repository), so it is kept out and
referenced instead. The code itself is open source and lives at
https://github.com/ACE-Step/ACE-Step (Apache 2.0 / MIT). A local copy for
reference is in the workbench at
`~/workspace/sandbox/playground-tests/music-tools/ace-step/`, and the free
Colab notebook (which sets the model up from the official demo Space) is
linked below. This folder holds OUR engine — the wrapper, the pipeline, and
the singing tools — which is what makes the app use ACE-Step. Nothing here
is a copy of the ACE-Step code itself.

## It is free — and what "free always" really means

The code is free forever. ACE-Step 1.5 is Apache 2.0 (repo LICENSE) / MIT
(model card) — permissive, commercial use allowed, no per-song fee, no
account, no credits. Once the weights are downloaded, generation costs
nothing per song.

The one honest limit: the app is an HTML page in a browser, and ACE-Step is
a Python model that needs a GPU. The app cannot run the model inside the
browser. It calls a server — you paste the server's URL into the app's
Engine Plug-Ins tab (ACE-Step Endpoint URL), and the app sends the song
request there. The free server is a Google Colab GPU (free tier). A Colab
session is free, but it is not always-on: a session times out (about 12
hours at most, often less when idle) and the GPU is not guaranteed. So
generation is free whenever a free GPU server is running, and the code costs
nothing ever. There is no per-song fee, and nothing here phones home to a
paid service.

## How to run it free (Google Colab)

1. Open the saved Colab notebook:
   https://colab.research.google.com/drive/1SvnoeRJUEinHOtTlty9eoyrGlhy5BKVw
   (It already has the ACE-Step 1.5 setup from the official demo Space,
   ACE-Music/Ace-Step-v1.5. Use a free T4 GPU runtime.)
2. If the runtime was recycled, the weights download again
   (acestep-v15-base 4.79 GB + the 0.6B LM from
   ACE-Music/acestep-5Hz-lm-0.6B 1.33 GB + VAE + Qwen3-Embedding-0.6B).
   Fixes that were needed before: spacy 3.8.7 (3.8.4 has no Python 3.13
   build), transformers 4.57.6 (the v1.5 code needs layer_type_validation),
   install vector-quantize-pytorch. Do NOT use the Lyric2Vocal LoRA — its
   repo returns 401/Not Found. Use the base v1.5 model + 0.6B LM.
3. Run the generation in the mode you want:
   - Text-to-song: lyrics + style prompt, ACE-Step writes its own melody.
   - Cover / lego (the v12 Hybrid): src_audio = our bed (the melody/pacing),
     reference_audio = a voice sample (the timbre). This is how First Light
     is sung in Phoenix's phone voice — our LIGHT bed + a 15-second sample
     of Encouraging Blossom. Parameters: F minor, 96 BPM, 4/4, 60.0 s,
     Female, thinking false, inference_steps 8 (turbo), seed 96, "en".
4. The server gives back an MP3 (or a URL to one). Download it home.
5. In the Grove Studio app, open the Engine Plug-Ins tab, paste the
   server's URL into "ACE-Step Endpoint URL", and tap Save Local Endpoints.
   The app will then generate through that server. (The URL is stored
   privately in that browser only. When the Colab session ends, paste the
   new session's URL.)

## The local bridge (optional)

`grove_vocal_engine.py --serve` starts a local server on
http://127.0.0.1:7865 that serves the Grove Studio app and provides
`/api/generate`. It forwards song requests to a Colab ACE-Step server (set
the Colab URL in the engine) or to a local ACE-Step install. This is how
the app is used from a computer that can run the bridge. It does not run on
a phone — the phone's browser reaches the app on GitHub Pages and talks to
whatever server URL is pasted into Engine Plug-Ins.

## The voice, the standard

The engine locks Jesse's Voice Standard (low warm lead, bright air on top,
no tremor, voice sitting inside the bed at a -0.4 dB gap) and the taste
line "Home, not circus." The v12 Hybrid (cover / lego mode) is the path
that sings our exact LIGHT melody in a voice shaped like Phoenix's phone
voice — the bed carries the melody, the phone-voice sample carries the
timbre, and ACE-Step's real singing voice carries the human quality.

## License

ACE-Step 1.5: Apache 2.0 (repo LICENSE) / MIT (Hugging Face model card).
Our Grove engine files (`grove_vocal_engine.py`, `grove_vocal_pipeline.py`,
`song_singing_tools.py`): ours, kept with the app. The model weights are
downloaded from Hugging Face when the server runs; they are not in this
folder.
