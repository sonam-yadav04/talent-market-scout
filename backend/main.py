# import argparse
# import json
# import re
# import sys
import uuid
from pathlib import Path
from langgraph.types import Command
from app.graph import build_graph
from fastapi import FastAPI , HTTPException
from pydantic import BaseModel

app = FastAPI(title="Talent Market Scout Agent")

graph = build_graph()

class AgentRequest(BaseModel):
    role:str
    location:str
class ResumeRequest(BaseModel):
    thread_id:str
    answers:list[str]   
    

@app.post("/run")
def run_agent(request: AgentRequest):
    
    thread_id =  str(uuid.uuid4())
    config = { "configurable": {"thread_id": thread_id } }

    result = graph.invoke( {  "request": {  "role": request.role,  "location": request.location}},config)

    if "__interrupt__" in result:
        questions = result["__interrupt__"][0].value["questions"]

        return {
            "status": "needs_input",
            "thread_id": thread_id,
            "questions": questions
        }

    if "brief" not in result:
        raise HTTPException(
            status_code=500,
            detail="Agent finished without generating a brief."
        )

    return {
        "status": "completed",
        "brief": result["brief"],
        "brief_markdown": result["brief_markdown"]
    }


@app.post("/resume")
def resume_agent(request: ResumeRequest):

    config = {
        "configurable": {
            "thread_id": request.thread_id
        }
    }

    result = graph.invoke(
        Command(resume=request.answers),
        config
    )

    if "__interrupt__" in result:
        questions = result["__interrupt__"][0].value["questions"]

        return {
            "status": "needs_input",
            "thread_id": request.thread_id,
            "questions": questions
        }

    if "brief" not in result:
        raise HTTPException(
            status_code=500,
            detail="Agent finished without generating a brief."
        )

    return {
        "status": "completed",
        "brief": result["brief"],
        "brief_markdown": result["brief_markdown"]
    }   
    

# SAMPLES_DIR = Path(__file__).resolve().parents[1] / "samples"


# def slugify(text: str) -> str:
#     return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

# def run_agent(request: dict, ask=input, thread_id: str | None = None) -> dict:
#     """Run the graph. If it pauses, ask the user and resume on the same thread."""
#     graph = build_graph()
#     config = {"configurable": {"thread_id": thread_id or str(uuid.uuid4())}}

#     result = graph.invoke({"request": request}, config)
#     while "__interrupt__" in result:
#         questions = result["__interrupt__"][0].value["questions"]
#         print("\nThe agent needs more information:")
#         answers = [ask(f"  {q} ") for q in questions]
#         result = graph.invoke(Command(resume=answers), config)
#     return result

# def save_outputs(result: dict, out_dir: Path) -> None:
#     out_dir.mkdir(parents=True, exist_ok=True)
#     (out_dir / "brief.json").write_text(
#         json.dumps(result["brief"], indent=2, ensure_ascii=False), encoding="utf-8"
#     )
#     (out_dir / "brief.md").write_text(result["brief_markdown"], encoding="utf-8")


# def main():
#     sys.stdout.reconfigure(encoding="utf-8")
#     parser = argparse.ArgumentParser(description="Talent Market Scout Agent")
#     parser.add_argument("--role", required=True, help='e.g. "Data Analyst"')
#     parser.add_argument("--location", required=True, help='e.g. "Bangalore"')
#     parser.add_argument("--out", help="output folder (default: ../samples/<role>-<location>)")
#     args = parser.parse_args()

#     request = {"role": args.role, "location": args.location}
#     result = run_agent(request)

#     if "brief" not in result:
#         print("The run finished without a brief. Run notes:", result.get("run_notes"))
#         sys.exit(1)

#     print("\n" + result["brief_markdown"])
#     out_dir = Path(args.out) if args.out else SAMPLES_DIR / slugify(f"{args.role}-{args.location}")
#     save_outputs(result, out_dir)
#     print(f"Saved brief.json and brief.md to {out_dir}")


# if __name__ == "__main__":
#     main()