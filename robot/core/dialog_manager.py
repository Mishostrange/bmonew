from robot.core.event_bus import bus, Events
from robot.memory.chroma_memory import memory

class DialogManager:
    def __init__(self):
        bus.subscribe(Events.TRANSCRIPT_FINAL, self.handle_user_input)
        bus.subscribe(Events.EMOTION_DETECTED, self.handle_emotion_change)
        
        self.current_child_emotion = "neutral"
        self.active_module = "free_chat" # e.g. "emotion_learning"
        
    async def handle_emotion_change(self, emotion: str):
        self.current_child_emotion = emotion
        print(f"Child emotion updated: {emotion}")
        
    async def handle_user_input(self, text: str):
        # 1. Query memory for relevant past facts
        relevant_facts = memory.query_facts(text, n_results=2)
        fact_context = "\n".join(relevant_facts) if relevant_facts else ""
        
        # 2. Check current autism module and inject module-specific prompt
        module_prompt = ""
        if self.active_module == "emotion_learning":
            module_prompt = "Module: Emotion Learning. Ask the child to identify an emotion or explain how they are feeling."
            
        # 3. Construct the prompt with context
        system_context = f"""
Current Child Emotion: {self.current_child_emotion}
Relevant Facts from Memory: {fact_context}
{module_prompt}
"""
        # Publish to LLM
        await bus.publish(Events.LLM_RESPONSE_CHUNK, {"text": text, "context": system_context})

# Initialize
dialog_manager = DialogManager()
