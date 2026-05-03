# NPC generator — style corpus (optional)

- Keep sheets **playable at the table**: one-line summary + a few stats.
- **voice_notes** should give the actor model something concrete: rhythm, vocabulary, verbal tics.
- **tts_voice_id** can be a path to a reference WAV for XTTS or a registry key your client resolves.

Example voice_notes:

```json
{
  "accent": "rural, drops final g's",
  "personality_cues": "curt, suspicious; uses mining jargon",
  "tts_voice_id": "voices/miner_ref.wav"
}
```
