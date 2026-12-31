import unittest
from unittest.mock import patch
from main import run_agent, slugify 
from types import SimpleNamespace
from langgraph.types import  Command
class TestSlugify(unittest.TestCase):
 def test_turns_text_into_safe_string(self):
    cases = [
         ("Data Analysis", "data-analysis"),
         ("python/ Backend developer", "python-backend-developer"),
    ]
    for text,expected in cases:
        with self.subTest(text=text):
         self.assertEqual(slugify(text),expected)
            
 def test_only_symbols(self):       
    self.assertEqual(slugify("!!!"),"")

class FakeGraph:
    def __init__(self,results):
        self.results = list(results)
        self.calls =[]
    def invoke(self,value,config):
        self.calls.append((value, config))
        return self.results.pop(0)
def paused(ques):
    return {"__interrupt__":[SimpleNamespace(value={"ques":ques})]}     

REQUEST = {"role":"engineer","location":"texas"}


class testRunagent(unittest.TestCase):    
   def test_no_pause_never_asks_and_returns_the_result(self):
      graph = FakeGraph([{"brief":{"Summary":"S"}}])
      asked = []
      
      with patch("main.build_graph",return_value=graph):
          result = run_agent(REQUEST,ask= lambda q: asked.append(q))
      
      self.assertEqual(asked,[])
      self.assertEqual(len(graph.calls),1)
      self.assertEqual(graph.calls[0][0],{"request":REQUEST})
      self.assertEqual(result,{"brief":{"Summary":"S"}})     


def test_pause_asks_each_question_and_resumes_with_the_answers(self):
        graph = FakeGraph([paused(["Which engineer?", "Which city?"]), {"brief": {}}])
        typed = iter(["software", "Austin"])
        prompts = []

        def fake_ask(prompt):
            prompts.append(prompt)
            return next(typed)

        with patch("main.build_graph", return_value=graph):
            run_agent(REQUEST, ask=fake_ask)

        self.assertEqual(len(graph.calls), 2)                          
        self.assertIn("Which engineer?", prompts[0])                   
        self.assertIn("Which city?", prompts[1])
        resume_input, resume_config = graph.calls[1]
        self.assertIsInstance(resume_input, Command)                   
        self.assertEqual(resume_input.resume, ["software", "Austin"]) 
        self.assertEqual(graph.calls[0][1], resume_config)        
        
        
if __name__ == "__main__" :
    unittest.main()     