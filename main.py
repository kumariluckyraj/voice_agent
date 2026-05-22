
"""
voice-claude: Hands-free voice input for Claude Code CLI.
Press SPACE to start speaking (or run with --auto for fully hands-free VAD mode).
"""

import sys, argparse
from voice_input import listen_and_transcribe
from agent_bridge import AgentBridge

def manual_trigger_loop(bridge: AgentBridge):
    """Press ENTER to record, auto-submits after silence."""
    print("=" * 50)
    print("  voice-claude  |  hands-free mode")
    print("  Press ENTER to speak. Type 'exit' to quit.")
    print("=" * 50 + "\n")

    while bridge.is_alive():
        try:
            user_input = input("[ Press ENTER to speak, or type directly ] ")
            if user_input.lower() in ("exit", "quit", ":q"):
                bridge.send("/exit")
                break
            elif user_input == "":
             
                text = listen_and_transcribe()
                if text:
                    bridge.send(text)
            else:
           
                bridge.send(user_input)
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break

def auto_loop(bridge: AgentBridge):
    """Fully hands-free: continuously listens, no key needed."""
    print("=" * 50)
    print("  voice-claude  |  AUTO mode (fully hands-free)")
    print("  Just speak. Pause to submit. Ctrl+C to quit.")
    print("=" * 50 + "\n")

    while bridge.is_alive():
        try:
            text = listen_and_transcribe()
            if text:
                if any(phrase in text.lower() for phrase in ["exit now", "quit agent", "stop agent"]):
                    bridge.send("/exit")
                    break
                bridge.send(text)
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break

def main():
    parser = argparse.ArgumentParser(description="Voice input wrapper for Claude Code")
    parser.add_argument("--auto", action="store_true",
                        help="Fully hands-free auto-listen mode (no key press needed)")
    args = parser.parse_args()

    bridge = AgentBridge()
    bridge.start()

    if args.auto:
        auto_loop(bridge)
    else:
        manual_trigger_loop(bridge)

    bridge.wait()

if __name__ == "__main__":
    main()