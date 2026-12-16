from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START , END, StateGraph
from app.state import State
from app.nodes import check_clarity,clarify,intake,plan_search

def route_after_clarity(state:State)->str:
    return "clarify" if state.get("questions") else "plan_search"

def build_graph():
    
    graph = StateGraph(State)
    # adding nodes
    graph.add_node("intake",intake)
    graph.add_node("check_clarity", check_clarity)
    graph.add_node("clarify", clarify)
    graph.add_node("plan_search", plan_search)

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
    graph.add_edge("plan_search",END)
  
    return graph.compile(checkpointer=MemorySaver())

   


