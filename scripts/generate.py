#!/usr/bin/env python3
"""
ModelScope Image Generation Script

Generate AI images using ModelScope's Tongyi-MAI/Z-Image-Turbo model.
Based on the official ModelScope API example.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

try:
    import requests
    from PIL import Image
    from io import BytesIO
except ImportError:
    print("Installing required dependencies...")
    import subprocess
    subprocess.run([
        sys.executable, "-m", "pip", "install",
        "requests", "Pillow"
    ], check=True)
    import requests
    from PIL import Image
    from io import BytesIO


# Configuration
BASE_URL = "https://api-inference.modelscope.cn/"
DEFAULT_MODEL = "Tongyi-MAI/Z-Image-Turbo"
DEFAULT_TIMEOUT = 300
DEFAULT_SAVE_PATH = "result_image.jpg"


def get_api_key():
    """Get API key from environment variable or .env file."""
    # Try environment variable first
    api_key = os.environ.get("MODELSCOPE_API_KEY")
    if api_key:
        return api_key

    # Try .env file
    skill_dir = Path(__file__).parent.parent
    env_file = skill_dir / ".env"
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line.startswith("MODELSCOPE_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")

    return None


def generate_image(
    prompt: str,
    model: str = DEFAULT_MODEL,
    api_key: str = None,
    timeout: int = DEFAULT_TIMEOUT,
    save_path: str = DEFAULT_SAVE_PATH,
    async_mode: bool = True
):
    """
    Generate an image using ModelScope API.

    Args:
        prompt: Text prompt for image generation
        model: Model ID to use
        api_key: ModelScope API key
        timeout: Maximum time to wait in seconds
        save_path: Path to save the generated image
        async_mode: Use async mode (recommended)

    Returns:
        Path to the saved image
    """
    if not api_key:
        raise ValueError(
            "MODELSCOPE_API_KEY not set. Please set it as an environment variable "
            "or create a .env file with: MODELSCOPE_API_KEY=ms-your-key-here"
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    if async_mode:
        headers["X-ModelScope-Async-Mode"] = "true"

    # Submit generation request
    print(f"Generating image with model: {model}")
    print(f"Prompt: {prompt}")

    response = requests.post(
        f"{BASE_URL}v1/images/generations",
        headers=headers,
        json={
            "model": model,
            "prompt": prompt,
        },
    )

    response.raise_for_status()
    result = response.json()

    if async_mode:
        # Get task ID and poll for result
        task_id = result.get("task_id")
        if not task_id:
            raise RuntimeError(f"No task_id in response: {result}")

        print(f"Task ID: {task_id}")
        print("Waiting for image generation...")

        start_time = time.time()
        while True:
            if time.time() - start_time > timeout:
                raise TimeoutError(f"Image generation timed out after {timeout} seconds")

            # Check task status
            result_response = requests.get(
                f"{BASE_URL}v1/tasks/{task_id}",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "X-ModelScope-Task-Type": "image_generation",
                },
            )

            result_response.raise_for_status()
            data = result_response.json()

            task_status = data.get("task_status")

            if task_status == "SUCCEED":
                print("Image generated successfully!")
                image_url = data["output_images"][0]
                break
            elif task_status == "FAILED":
                raise RuntimeError(f"Image generation failed: {data}")

            print(f"Status: {task_status}... waiting")
            time.sleep(5)

    else:
        # Sync mode - image URL in response
        image_url = result.get("output_images", [{}])[0].get("url")
        if not image_url:
            raise RuntimeError(f"No image URL in response: {result}")

    # Download and save the image
    print(f"Downloading image from: {image_url}")
    image_response = requests.get(image_url)
    image_response.raise_for_status()

    # Save image
    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)

    image = Image.open(BytesIO(image_response.content))
    image.save(save_path)

    print(f"Image saved to: {save_path.absolute()}")
    return save_path.absolute()


def main():
    """Main entry point for command-line usage."""
    parser = argparse.ArgumentParser(
        description="Generate AI images using ModelScope API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python run.py generate.py --prompt "A golden cat"

  # With Chinese prompt
  python run.py generate.py --prompt "一只金色的猫"

  # Custom save path
  python run.py generate.py --prompt "A sunset" --save-path "sunset.png"

  # Using standard quality model
  python run.py generate.py --prompt "A portrait" --model "Tongyi-MAI/Z-Image"
        """
    )

    parser.add_argument(
        "--prompt",
        required=True,
        help="Text description of the image to generate"
    )

    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Model ID to use (default: {DEFAULT_MODEL})"
    )

    parser.add_argument(
        "--save-path",
        default=DEFAULT_SAVE_PATH,
        help=f"Path to save the generated image (default: {DEFAULT_SAVE_PATH})"
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Maximum wait time in seconds (default: {DEFAULT_TIMEOUT})"
    )

    parser.add_argument(
        "--sync",
        action="store_true",
        help="Use synchronous mode instead of async"
    )

    args = parser.parse_args()

    try:
        api_key = get_api_key()
        generate_image(
            prompt=args.prompt,
            model=args.model,
            api_key=api_key,
            timeout=args.timeout,
            save_path=args.save_path,
            async_mode=not args.sync
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
