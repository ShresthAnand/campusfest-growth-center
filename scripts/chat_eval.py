"""Live copilot checks against a running deployment.
Usage: python scripts/chat_eval.py https://your-app.vercel.app
Each case sends a conversation and prints the answer, the tools used and any proposals."""
import json, sys, time
import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5050").rstrip("/")
CASES = [
    ("grounded+calc", "2025-04-20", ["What share of verified visitors were walk-ins, and what was cost per visitor for Paid Social vs Student Referrals?"]),
    ("diagnosis", "2025-03-20", ["Where is the biggest bottleneck right now and which campaign is weakest at it?"]),
    ("follow-up", "2025-04-20", ["Which campaign had the best show-up rate?", "And how many visitors did it bring compared with the worst one?"]),
    ("cannot-answer", "2025-04-20", ["Which college do most of our attendees come from, and what was ticket revenue?"]),
    ("as-of discipline", "2025-03-01", ["How many people attended the festival?"]),
    ("task proposal", "2025-04-20", ["Paid Social looks expensive. Recommend what to do and create a task for the owner."]),
]


def run(name, as_of, turns):
    hist = []
    print("=" * 90, f"\n[{name}] as of {as_of}")
    for q in turns:
        hist.append({"role": "user", "content": q})
        t = time.time()
        r = httpx.post(BASE + "/api/chat", json={"history": hist, "as_of": as_of}, timeout=180).json()
        dt = time.time() - t
        ans = r.get("text") or r.get("error")
        print(f"\nQ: {q}\n({dt:.0f}s, {r.get('provider')}) tools: {[x['tool'] for x in r.get('trace', [])]}")
        print("A:", ans)
        for p in r.get("proposals") or []:
            print("PROPOSAL:", json.dumps(p)[:300])
        hist.append({"role": "assistant", "content": ans or ""})
        time.sleep(int(__import__("os").environ.get("EVAL_PAUSE", "0")))


if __name__ == "__main__":
    only = sys.argv[2:] or None
    for c in CASES:
        if not only or c[0] in only:
            run(*c)
