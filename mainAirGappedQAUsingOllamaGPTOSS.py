import ollama

# This is the main entry point of the script
if __name__ == "__main__":
    # --- CONFIGURATION ---
    MODEL_TO_USE = "gpt-oss:120b"
    USER_PROMPT = "Tell me a random fun fact about the Roman Empire"


    # --- EXECUTION ---
    try:
        print(f"Using model: {MODEL_TO_USE}")
        print(f"Sending prompt: \"{USER_PROMPT}\"\n")

        # Call the generate function
        response = ollama.generate(
            model=MODEL_TO_USE,
            prompt=USER_PROMPT
        )

        # Print the final result
        print("\n--- Ollama's Response ---")
        print(response['response'])
        print("-------------------------\n")

    except Exception as e:
        print(f"An error occurred: {e}")