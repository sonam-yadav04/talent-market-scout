from pydantic import BaseModel ,Field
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