"""Hugging Face Space entry point: hosts the FinRAG API with Gradio.

A free account can run Gradio Spaces on ZeroGPU. Gradio starts the server there, and the API is
the same FastAPI app as everywhere else, with its web page switched on. The engine runs on the CPU, so no GPU is requested.
"""

import ctypes
import os
import sys

if sys.platform == "linux":
    # By default the C library keeps freed memory for every thread. Two pools, and return the rest.
    libc = ctypes.CDLL(None)
    for option, value in ((-8, 2), (-3, 131072), (-1, 131072)):
        libc.mallopt(option, value)

# Fixed for a small shared CPU. They must be set before NumPy, LangSmith and Gradio are imported.
for name, value in dict(
    FINRAG_PAGE="1",
    FINRAG_SECURE_COOKIE="1",
    GRADIO_ANALYTICS_ENABLED="False",
    LANGSMITH_TRACING="false",
    OPENBLAS_NUM_THREADS="1",
).items():
    os.environ.setdefault(name, value)

import spaces  # noqa: E402, F401  Reports to ZeroGPU that the Space has started. Import it before Gradio.
import gradio as gr  # noqa: E402
import uvicorn  # noqa: E402

from finrag.api import app as api  # noqa: E402

with gr.Blocks(title="FinRAG") as page:
    gr.Markdown("Ask questions on the [main page](/). The API documentation is at [/docs](/docs).")

# Everything under /gradio needs an API key, like the rest of the service.
app = gr.mount_gradio_app(
    api, page, path="/gradio", show_error=False, run_history=False, footer_links=[], ssr_mode=False, mcp_server=False
)

if __name__ == "__main__":
    # One process: sessions and rate limits live in its memory.
    uvicorn.run(app, host="0.0.0.0", port=7860, access_log=False, server_header=False, proxy_headers=False)
