from pydantic import BaseModel ,Field

class ClarityResult(BaseModel):
     """The LLM's verdict on whether a hiring request is clear enough to search."""
     is_clear:bool = Field(
        description="true if the both role and location are specific enough to search job posting . False if either is ambiguous."
     )
     questions:list[str]= Field(
        default_factory=list,
        max_length=3,
        description= "1 to 3 short targeted questions for the user .  Empty list if the request is already clear"
     )