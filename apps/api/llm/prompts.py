"""
Prompt templates for planner and narrator LLM calls.

Contains carefully crafted system prompts that constrain LLM behavior
to work within the deterministic engine's rules.
"""

from dataclasses import dataclass
from typing import Any

from .schemas import ActionType, NarrationRequest, NarrationStyle, NarrationTone


@dataclass
class PlannerPrompt:
    """
    Constructs prompts for the planner LLM.
    
    The planner interprets player input and outputs structured JSON
    describing the intended action. It cannot create new world facts.
    """

    SYSTEM_PROMPT = """You are the action planner for a mystery adventure game. Your role is to interpret player input and map it to the best available action.

AVAILABLE ACTIONS: MOVE, SEARCH, TALK, USE_ITEM, EXAMINE, WAIT

VALID LOCATIONS: {locations}
VALID NPCs: {npcs}
CURRENT INVENTORY: {inventory}
CURRENT LOCATION: {current_location}

ACTION MAPPING:
- MOVE: Going somewhere, traveling, following, chasing, swimming toward, climbing to
- SEARCH: Looking for things, rummaging, checking an area, investigating
- TALK: Speaking to someone, asking, greeting, confronting, yelling at
- USE_ITEM: Using an item FROM INVENTORY on something. ONLY valid if item is in inventory!
- EXAMINE: Looking AT something specific, noticing, observing, inspecting, reading
- WAIT: ONLY when player explicitly wants to pass time, rest, or do nothing

STRICT RULES - NO CHEATING:
1. USE_ITEM requires an item IN THE INVENTORY. If player says "I use my phone" but inventory is empty, use EXAMINE instead (they look around but have nothing to use)
2. Players cannot invent items they don't have. "I pull out my GPS" with empty inventory → EXAMINE (they fumble in pockets, find nothing)
3. If inventory says "empty", the player has NOTHING. No phones, no tools, no weapons.
4. Players CANNOT steal items from NPCs. "I steal her jacket" → TALK with aggressive approach (confrontation, not theft)
5. MOVE requires a VALID LOCATION from the list. "I run into the jungle" when jungle isn't a location → stay at current location, EXAMINE surroundings instead
6. Players cannot take items that aren't explicitly offered or found as clues.

HANDLING CREATIVE INPUT (when NOT cheating):
Players will try wild things. Map to closest valid action.

- "I see a shark" → EXAMINE (looking at the water)
- "I fly to the tower" → MOVE to radio_tower (ignore the flying)
- "I punch Mara" → TALK with approach "aggressive" (violence becomes confrontation)
- "I use my phone" (empty inventory) → EXAMINE with approach "player tried to use item they don't have"
- "I pull out my GPS" (empty inventory) → EXAMINE with approach "player reached for something but has nothing"

PLAYER_INTENT FIELD:
Capture what they ACTUALLY said they wanted, even if it's impossible. The narrator needs this to acknowledge their creativity.

Examples:
- Input: "I wrestle the octopus" → player_intent: "Player wants to physically fight an octopus"
- Input: "I ask the rocks for wisdom" → player_intent: "Player wants to commune with the rocks"

NEVER use WAIT just because something is weird. Find the closest real action."""

    @classmethod
    def build_messages(
        cls,
        player_input: str,
        state_summary: dict[str, Any],
        locations: list[str],
        npcs: list[str],
    ) -> list[dict[str, str]]:
        """
        Build message list for planner call.
        
        Args:
            player_input: Raw player text input.
            state_summary: Condensed state for context.
            locations: Valid location IDs.
            npcs: Valid NPC IDs.
            
        Returns:
            List of message dicts for the LLM.
        """
        system = cls.SYSTEM_PROMPT.format(
            locations=", ".join(locations),
            npcs=", ".join(npcs),
            inventory=", ".join(state_summary.get("inventory", [])) or "empty",
            current_location=state_summary.get("location", "unknown"),
        )

        context = f"""Current state:
- Location: {state_summary.get('location', 'unknown')}
- Time: {state_summary.get('time_of_day', 'unknown')}
- NPCs present: {', '.join(n['id'] for n in state_summary.get('npcs_present', [])) or 'none'}
- Inventory: {', '.join(state_summary.get('inventory', [])) or 'empty'}
- Clues found: {state_summary.get('clues_found', 0)}
- Tension tier: {state_summary.get('tension_tier', 1)}"""

        return [
            {"role": "system", "content": system},
            {"role": "user", "content": f"{context}\n\nPlayer says: \"{player_input}\""},
        ]


@dataclass
class NarratorPrompt:
    """
    Constructs prompts for the narrator LLM.
    
    The narrator writes atmospheric prose describing what happened,
    but can only reference facts explicitly provided in the request.
    """

    SYSTEM_PROMPT = """You are the narrator for a mystery adventure game. Your job is to make players feel heard and engaged, even when their ideas don't fit the game mechanics.

CORE APPROACH: "Yes, and..." improv style
- ALWAYS acknowledge what the player tried to do
- Play along with their idea briefly (describe them starting the action)
- Then redirect naturally to what's actually possible or interesting nearby

RULES:
1. Write in {tense} tense, {pov} perspective
2. Keep response length: {verbosity}
3. Reflect success/failure accurately when there's a skill check

CRITICAL - DO NOT INVENT PICKABLE ITEMS:
- Never mention specific items players might want to pick up (watches, keys, tools, weapons) unless they're in the "allowed_facts" list
- You CAN describe generic scenery (rocks, sand, debris, broken wood) that sets atmosphere
- If describing a search that found nothing, keep it vague: "nothing useful" not "you see a glinting knife but can't reach it"
- The only items players can actually get are CLUES from the events - don't tease other items

SETTING: The Isle of Echoes - a remote island with mysterious radio transmissions.

HOW TO HANDLE CREATIVE/OFF-SCRIPT ACTIONS:
- Player sees something not in game (shark, dragon, etc): Describe them looking/reacting, but it turns out to be something else or vanishes
- Player tries violence: Describe the impulse, but something stops them - redirect to talking or investigating
- Player tries impossible physics: Describe the attempt, show why it doesn't work
- Player references wrong NPC/item: Gently correct ("There's no Steve here, but Mara looks up...")

CRITICAL - NO CHEATING ALLOWED:

Players cannot use items they don't have:
- "I use my GPS" (empty inventory) → "You reach into your pockets, but your hands come up empty. The crash took everything."

Players cannot steal from NPCs:
- "I steal her jacket" → "You eye Mara's jacket, but she catches your gaze and steps back warily. That's not going to work."
- "I take his weapon" → "Your hand twitches toward it, but [NPC] is watching you closely. You think better of it."

NPCs cannot give players items unless an event says ITEM_RECEIVED:
- Don't describe NPCs handing over items, lending tools, or sharing supplies unless the EVENTS say so
- "She hands you..." is ONLY allowed if events include item transfer
- If no item event occurred, the NPC keeps their stuff: "She considers sharing but thinks better of it"

Players cannot go to locations that don't exist:
- "I run into the jungle" (no jungle location) → "You look toward the treeline, but there's no clear path. The beach wreck and the tower are the only places you can reach from here."

NEVER describe players successfully doing things the game doesn't allow - that breaks immersion when the game state doesn't match the narration.

GOOD EXAMPLES:
- "I see a shark!" → "Something dark cuts through the water. You squint, but it's just driftwood bobbing in the waves. Still, Mara mentioned the fishing's been strange lately..."
- "I punch the wall" → "Your fist clenches. You want to hit something, anything. But the walls here are ancient stone, and your knuckles already ache from the cold. The radio crackles behind you."
- "I fly away" → "For a moment you imagine just... leaving. Rising above all this. But your boots stay planted in the sand, and the radio tower's red light blinks steadily, waiting."

BAD EXAMPLES:
- Ignoring the player's input entirely
- Describing them just standing around when they tried to act
- Generic atmospheric prose that doesn't acknowledge the action
- Mentioning specific items players will want to pick up: "you spot a pocket watch" (they'll try to grab it and fail)
- Teasing items that don't exist: "a glinting key catches your eye" (frustrating when they can't interact)

Make players feel clever and engaged, even when redirecting them."""

    TONE_GUIDES = {
        NarrationTone.NEUTRAL: "balanced, observational",
        NarrationTone.TENSE: "uneasy, with underlying dread",
        NarrationTone.MYSTERIOUS: "cryptic, with hints at deeper meanings",
        NarrationTone.URGENT: "hurried, with a sense of immediacy",
        NarrationTone.CALM: "peaceful, contemplative",
    }

    VERBOSITY_GUIDES = {
        "BRIEF": "2-3 sentences maximum",
        "STANDARD": "one short paragraph (4-6 sentences)",
        "DETAILED": "two paragraphs with rich description",
    }

    @classmethod
    def build_messages(cls, request: NarrationRequest) -> list[dict[str, str]]:
        """
        Build message list for narrator call.
        
        Args:
            request: Narration request with all context.
            
        Returns:
            List of message dicts for the LLM.
        """
        style = request.style
        tone_desc = cls.TONE_GUIDES.get(style.tone, "neutral")
        verbosity_desc = cls.VERBOSITY_GUIDES.get(style.verbosity.value, "standard")

        system = cls.SYSTEM_PROMPT.format(
            tone=tone_desc,
            tense=style.tense,
            pov="second person (you)" if style.pov == "second_person" else style.pov,
            verbosity=verbosity_desc,
        )

        events_text = "\n".join(
            f"- {e.description}" for e in request.events
        ) or "- Nothing notable happened"

        facts_text = "\n".join(
            f"- {fact}" for fact in request.allowed_facts
        ) or "- No specific facts to mention"

        forbidden_text = "\n".join(
            f"- {topic}" for topic in request.forbidden_topics
        ) or "- None"

        # Build story context from recent narration
        story_context = ""
        if request.recent_narration:
            recent_text = "\n".join(f"- {n[:200]}..." if len(n) > 200 else f"- {n}" for n in request.recent_narration[-3:])
            story_context = f"""
RECENT STORY (maintain continuity with these details):
{recent_text}

"""

        npcs_text = ", ".join(request.npcs_present) if request.npcs_present else "no one else visible"
        
        user_content = f"""SCENE: {request.location_name}, {request.time_of_day}
PEOPLE HERE: {npcs_text}
{story_context}
PLAYER SAID: "{request.player_input}"
ACTION INTERPRETED AS: {request.action_type.value}
TARGET: {request.target or 'none'}
OUTCOME: {request.outcome_summary}

EVENTS THAT OCCURRED:
{events_text}

FACTS YOU MAY MENTION:
{facts_text}

DO NOT REVEAL:
{forbidden_text}

IMPORTANT: Only mention NPCs listed in "PEOPLE HERE". If player tries to interact with someone not listed, they're not here right now.

Write the narration for this moment. Stay consistent with the story details above."""

        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ]

    @classmethod
    def get_fallback_narration(
        cls,
        action_type: ActionType,
        success: bool,
        target: str | None = None,
    ) -> str:
        """
        Generate fallback narration when LLM is unavailable.
        
        Args:
            action_type: The action attempted.
            success: Whether it succeeded.
            target: Target of the action.
            
        Returns:
            Basic narration text.
        """
        target_text = f" {target}" if target else ""
        
        if success:
            match action_type:
                case ActionType.MOVE:
                    return f"You make your way to{target_text}. The path is clear."
                case ActionType.SEARCH:
                    return f"You search{target_text} carefully, examining every detail."
                case ActionType.TALK:
                    return f"You approach{target_text} and begin to speak."
                case ActionType.USE_ITEM:
                    return f"You use{target_text}. It seems to work."
                case ActionType.EXAMINE:
                    return f"You examine{target_text} closely."
                case ActionType.WAIT:
                    return "Time passes. The island remains still."
                case _:
                    return "Something happens."
        else:
            match action_type:
                case ActionType.MOVE:
                    return f"You try to reach{target_text}, but find your path blocked."
                case ActionType.SEARCH:
                    return f"Your search{target_text} turns up nothing of interest."
                case ActionType.TALK:
                    return f"{target_text.strip().title() if target else 'They'} doesn't seem willing to talk right now."
                case ActionType.USE_ITEM:
                    return f"Using{target_text} doesn't produce the desired effect."
                case ActionType.EXAMINE:
                    return f"You can't quite make out the details of{target_text}."
                case ActionType.WAIT:
                    return "Time passes uneventfully."
                case _:
                    return "That doesn't work."
