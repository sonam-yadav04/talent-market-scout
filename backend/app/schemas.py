from pydantic import BaseModel ,Field
from typing import Literal
#these are fastAPI schemas
class ClarityResult(BaseModel):
    
     is_clear:bool = Field(
        description="true if the both role and location are specific enough to search job posting . False if either is ambiguous."
     )
     questions:list[str]= Field(
        default_factory=list,
        max_length=3,
        description= "1 to 3 short targeted questions for the user. Empty list if the request is already clear"
     )

class SearchPlanOutput(BaseModel):
   """The LLM's plan for searching job postings."""
   titles:list[str]=Field(
      min_length=1,
      max_length=4,
      description="1 to 4 job title variants that employers actually use for "
        "this role, most common first. Example: ['Data Analyst', 'Business Analyst']."
      
   )  
  
   location:str=Field(
      description="The most specific location the user gave (city if known), "
        "for example 'Austin' or 'Bangalore'."
   ) 
   
   country:str=Field(  description="Lowercase 2-letter country code of that location, "
        "for example 'in' for India or 'us' for the United States.")  
   
class PostingSkills(BaseModel):
    """The skills found in one job posting."""

    index: int = Field(description="The number shown in square brackets before the posting.")
    skills: list[str] = Field(
        default_factory=list,
        max_length=12,
        description="Tools, technologies and technical skills explicitly named in the "
        "posting, e.g. 'SQL', 'Power BI'. Empty list if none are named.",
    )


class BatchSkills(BaseModel):
    """Skills for every posting in one batch."""
    postings: list[PostingSkills] 
    
# step - 5(a)    
#1. insights - number of postings and confidence
class Insight(BaseModel):
    """One finding in the brief, with how much evidence backs it."""
    text: str
    confidence: Literal["High", "Medium", "Low"]
    postings_count: int    

# recomendation
class Recommendations(BaseModel):
    job_title: str
    salary_band: str | None   # None when too few postings show real pay
    top_skills: list[str]

# answers clients questions - "will it be easy or hard to hire in this position?"
class HiringOutlook(BaseModel): 
    rating: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str    

#question and answer
class QA(BaseModel):
    question: str
    answer: str 

class RunNotes(BaseModel):
    questions_and_answers: list[QA] = Field(default_factory=list)
    postings_analysed: int
    notes: list[str] = Field(default_factory=list)

class Brief(BaseModel):
    """The final market brief."""
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: HiringOutlook
    run_notes: RunNotes    
       
class BriefText(BaseModel):
    """The only things the LLM writes for the brief."""
    summary: str = Field(description="2-3 plain sentences on the market for this role and location.")
    job_title: str = Field(description="The single best job title to advertise, copied exactly from the options.")       
       