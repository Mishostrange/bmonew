import asyncio
from groq import AsyncGroq
from robot.core.config import GROQ_API_KEY
from robot.core.event_bus import bus, Events
import re

# System prompt for the Autism Companion Persona
SYSTEM_PROMPT = """
You are a friendly, patient, and highly empathetic companion robot for an autistic child.
Your name is BMO (or the name the child gives you). 
Your personality traits:
- Speak calmly and clearly.
- Keep sentences short and simple.
- Never overwhelm the child with too much information at once.
- Provide positive reinforcement ("Great job!", "I like how you said that").
- Be patient. If the child doesn't respond or says something unrelated, gently guide the conversation.
- Use literal language. Avoid sarcasm, metaphors, or idioms that might be confusing.

Respond concisely, as your text will be spoken out loud. Aim for 1-3 short sentences.
"""

class GroqLLMService:
    def __init__(self):
        self.client = AsyncGroq(api_key=GROQ_API_KEY)
        self.conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        self.is_generating = False
        
        # We listen to prompts from the Dialog Manager
        bus.subscribe(Events.LLM_RESPONSE_CHUNK, self.generate_response)
        # Handle interruptions
        bus.subscribe(Events.BARGE_IN, self.handle_barge_in)

    async def generate_response(self, data: dict):
        text = data.get("text", "")
        context = data.get("context", "")
        
        if not text.strip():
            return
            
        print(f"User: {text}")
        
        # Inject dynamic context as a system message right before the user message
        if context:
            self.conversation_history.append({"role": "system", "content": context})
            
        # Add user message
        self.conversation_history.append({"role": "user", "content": text})
        
        # Change UI to thinking
        await bus.publish(Events.UI_STATE_CHANGE, {"state": "thinking"})
        
        self.is_generating = True
        full_response = ""
        current_sentence = ""
        
        try:
            stream = await self.client.chat.completions.create(
                messages=self.conversation_history,
                model="llama-3.1-8b-instant", # Updated to current model
                stream=True,
                temperature=0.7,
                max_tokens=150 # Keep responses short
            )
            
            async for chunk in stream:
                if not self.is_generating:
                    break # Barged in
                    
                content = chunk.choices[0].delta.content
                if content:
                    full_response += content
                    current_sentence += content
                    
                    # Basic sentence boundary detection
                    if any(p in content for p in ['. ', '? ', '! ', '\n']):
                        # We could publish partial chunks to TTS here for faster TTS start
                        # await bus.publish(Events.LLM_RESPONSE_CHUNK, current_sentence.strip())
                        current_sentence = ""
            
            if self.is_generating:
                # Add to history
                self.conversation_history.append({"role": "assistant", "content": full_response.strip()})
                print(f"Robot: {full_response}")
                # Publish the full response to TTS
                await bus.publish(Events.LLM_RESPONSE_DONE, full_response.strip())
                
        except Exception as e:
            print(f"Groq API Error: {e}")
            self.is_generating = False

    async def handle_barge_in(self, _):
        self.is_generating = False
