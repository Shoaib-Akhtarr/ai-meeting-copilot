import time
from stealth_ui import StealthUI
from groq_engine import GroqEngine
from config import GROQ_API_KEY
from app_detector import detect_meeting_software

def smoke_test():
    print("[1] Verifying Single Definitive Professional Answer Generation...")
    engine = GroqEngine(api_key=GROQ_API_KEY)
    test_briefing = "Role: Senior Backend Engineer. Tech: Python, Redis, PostgreSQL, caching strategies."
    engine.set_pre_meeting_context(test_briefing)
    
    noisy_voice = "so uh how do you catch cash in validation when db change"
    print(f"Feeding voice: '{noisy_voice}'")
    
    full_buffer = ""
    clean_q = None
    for chunk in engine.generate_answer_stream(noisy_voice):
        full_buffer += chunk
        if not clean_q and "\n" in full_buffer:
            first_line = full_buffer.split("\n", 1)[0]
            if "INTENDED QUESTION:" in first_line:
                clean_q = first_line.split("INTENDED QUESTION:", 1)[1].strip().strip("*").strip()
    
    print(f"Reconstructed Clean Question: {clean_q}")
    
    # Extract professional answer
    ans = full_buffer
    if "\n" in full_buffer:
        ans = full_buffer.split("\n", 1)[1].strip()
    for prefix in ["💬 PROFESSIONAL ANSWER:", "PROFESSIONAL ANSWER:"]:
        if ans.startswith(prefix):
            ans = ans[len(prefix):].strip()

    print(f"\nSingle Professional Answer (len={len(ans)} chars):\n\"{ans}\"\n")
    
    # Verify it is ONE single continuous answer (no bullet points, no options)
    assert clean_q and len(clean_q) > 10, "Should reconstruct clean question"
    assert "cache" in clean_q.lower(), "Should deduce 'cache'"
    assert "Option 1" not in ans and "Option 2" not in ans, "Must not contain multiple options"
    assert not ans.startswith("●") and not ans.startswith("- "), "Must be a unified spoken answer, not a bullet list"
    assert "I " in ans or "In my " in ans, "Must be spoken in first person"
    print("Single Professional Answer Verification: PASSED!")

    print("[2] Verifying Liquid Glass UI with Single Answer...")
    ui = StealthUI()
    ui.update_clean_question(clean_q, noisy_voice)
    ui.set_answer_text(ans)
    ui.update()
    time.sleep(1)
    ui.destroy()
    print("UI Render: PASSED!")

    print("\nALL SINGLE PROFESSIONAL ANSWER TESTS PASSED!")

if __name__ == "__main__":
    smoke_test()
