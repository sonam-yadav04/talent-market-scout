from langgraph.types import Command
from app.graph import build_graph

def run(request: dict, thread_id: str):
    graph = build_graph()
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke({"request": request}, config)

    # While the graph is paused, ask the user and resume
    while "__interrupt__" in result:
        questions = result["__interrupt__"][0].value["questions"]
        print("\nThe agent needs more info:")
        answers = [input(f"  {q} ") for q in questions]
        result = graph.invoke(Command(resume=answers), config)

    return result


if __name__ == "__main__":
    print("=== Clear request ===")
    r1 = run({"role": "Data Analyst", "location": "Bangalore"}, "run-clear")
    print("answers:", r1["answers"])
    print("plan:", r1["search_plan"])

    print("\n=== Ambiguous request ===")
    r2 = run({"role": "Engineer", "location": "Texas"}, "run-ambiguous")
    print("answers:", r2["answers"])
    print("plan:", r2["search_plan"])

