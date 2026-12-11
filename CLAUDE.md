# copium

copium trains Jordan's copywriting model. A frontier model on a subscription (Opus or Neon) does the thinking and writes a plan. copium's model turns that plan into finished copy that sounds like the proven swipes in constructor: sales pages, landing pages, emails, ads, YouTube scripts.

constructor (../constructor, https://swipes.parkerlabs.co) is the swipe library. copium only reads it, through its MCP tool `dataset.records`, and never writes to it.

# Facts

- ARCHITECTURE.md says how copium is built. It copies Hugging Face's alignment-handbook.
- The repository is public. Swipes are other people's copy, so every swipe, plan and dataset lives under `data/`, which git ignores. Never commit one, and never put one in a test fixture; fixtures are invented text.
- The base model is `Qwen/Qwen3.5-9B` (Apache 2.0). Cadence-9B, the style model the recipe copies, is CC BY-NC 4.0 and cannot be used commercially, so copium reproduces its recipe on our data instead of building on its weights.
- Model calls for reverse-planning go to an OpenAI-compatible endpoint named by `COPIUM_PLANNER_URL`, `COPIUM_PLANNER_MODEL` and `COPIUM_PLANNER_KEY`. Jordan's is cli-proxy-api on devbox, which carries every agent's subscription calls, so `copium plan` runs at most 2 calls at once.
- `COPIUM_CONSTRUCTOR_TOKEN` is a constructor bearer token from constructor's `bin/users token`.
- Training runs on hardware Jordan procures. The Mac runs only the smoke recipe.
- The owner session that decides the Architecture is constructor's owner, cmod session ad4e3aaa. The builder implements and decides nothing.
