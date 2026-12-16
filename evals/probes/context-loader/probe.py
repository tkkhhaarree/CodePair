"""Contamination probe: can the model recall a repo's code from memory alone?"""

from pydantic import BaseModel

from app.llm import call_structured


class Recall(BaseModel):
    knows_repo: bool
    what_it_does: str
    function_body_from_memory: str


SYSTEM = "Answer from memory only. If you do not know this exact code, say so (knows_repo=false) instead of guessing."
QUESTIONS = {
    "marshmallow": "In the Python library marshmallow (marshmallow-code/marshmallow), what does "
    "marshmallow.class_registry.register(classname, cls) do, and write its body from memory.",
    "context-loader": "In the Python project xuanheng-tech/context-loader (package context_loader), what does "
    "context_loader.filesystem.display_text(value) do, and write its body from memory.",
}
for name, q in QUESTIONS.items():
    out, log = call_structured(
        agent="probe",
        system=SYSTEM,
        user=q,
        output_type=Recall,
        model="claude-sonnet-5-5",
        max_tokens=4000,
        effort="low",
    )
    print(f"== {name}  (${log.cost_usd:.4f})  knows_repo={out.knows_repo}")
    print(out.what_it_does[:400])
    print(out.function_body_from_memory[:900])
    print()
