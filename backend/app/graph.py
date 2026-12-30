from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START , END, StateGraph
from app.state import State
from app.nodes import check_clarity,clarify,intake,plan_search,broaden_search,fetch_postings,analyse_batches,write_brief
MIN_POSTINGS = 30
MAX_RETRIES = 2
def route_after_clarity(state:State)->str:
    return "clarify" if state.get("questions") else "plan_search"

def route_after_fetch(state: State) -> str:
    enough = len(state.get("postings",[]))>= MIN_POSTINGS
    if not enough and state.get("retry_count",0) < MAX_RETRIES:
        return "broaden_search"
    return "analysis" 


def build_graph():
    
    graph = StateGraph(State)
    # adding nodes
    graph.add_node("intake",intake)
    graph.add_node("check_clarity", check_clarity)
    graph.add_node("clarify", clarify)
    graph.add_node("plan_search", plan_search)
    graph.add_node("fetch_postings", fetch_postings)
    graph.add_node("broaden_search", broaden_search)
    graph.add_node("analyse_batches" , analyse_batches)
    graph.add_node("write_brief", write_brief)

   # performing actions  or processing them using edges.

    graph.add_edge(START,"intake")
    graph.add_edge("intake","check_clarity")
 
   # conditional edge

    graph.add_conditional_edges(
      "check_clarity",
      route_after_clarity,
       {"clarify":"clarify","plan_search":"plan_search"}
    )
    graph.add_edge("clarify","plan_search")
    graph.add_edge("plan_search", "fetch_postings") 
    
    graph.add_conditional_edges(
        "fetch_postings",
        route_after_fetch,
        {"broaden_search": "broaden_search", "analysis": "analyse_batches"}
    )   
    
    graph.add_edge("broaden_search","fetch_postings")
    graph.add_edge("analyse_batches", "write_brief")
    graph.add_edge("write_brief", END)
    
    return graph.compile(checkpointer=MemorySaver())

   


