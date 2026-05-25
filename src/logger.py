import asyncio
import time
import msgpack

# --- Config -------------------------------------------------------------------

QUEUE_MAX_SIZE  = 10_000
BATCH_SIZE      = 64
FLUSH_INTERVAL  = 2.0
BUFFER_SIZE     = 256 * 1024  # 256 KB write buffer per file

# --- Internal state -----------------------------------------------------------

_general_queue: asyncio.Queue = None
_trades_queue:  asyncio.Queue = None
_worker_task:   asyncio.Task  = None
_packer = msgpack.Packer(use_bin_type=True)

# --- Public API ---------------------------------------------------------------

async def start_logger(ticker):
    """Initialise queues and start the background writer. Call once at startup."""
    global _general_queue, _trades_queue, _worker_task
    _general_queue = asyncio.Queue(maxsize=QUEUE_MAX_SIZE)
    _trades_queue  = asyncio.Queue(maxsize=QUEUE_MAX_SIZE)
    _worker_task   = asyncio.create_task(_writer_worker(ticker))


async def stop_logger():
    """Drain remaining records and shut down the writer. Call on shutdown."""
    if _worker_task is None:
        return
    # Signal the worker that we're done, then wait for it to flush.
    await _general_queue.put(None)
    await _trades_queue.put(None)
    await _worker_task


async def log_general(data: dict):
    """Enqueue a general log record. Returns immediately — no disk I/O here."""
    data["ts"] = time.time()
    try:
        _general_queue.put_nowait(data)
    except asyncio.QueueFull:
        pass


async def log_trade(data: dict):
    """Enqueue a trade log record. Returns immediately — no disk I/O here."""
    data["ts"] = time.time()
    try:
        _trades_queue.put_nowait(data)
    except asyncio.QueueFull:
        pass

# --- Background writer --------------------------------------------------------

async def _writer_worker(ticker):
    general_done = False
    trades_done  = False

    with (
        open(f"logs/general_{ticker}.msgpack", "ab", buffering=BUFFER_SIZE) as gf,
        open(f"logs/trades_{ticker}.msgpack",  "ab", buffering=BUFFER_SIZE) as tf,
    ):
        last_flush = time.monotonic()

        while not (general_done and trades_done):
            if not general_done:
                record = await _general_queue.get()
                if record is None:
                    general_done = True
                else:
                    gf.write(_packer.pack(record))
                    count = 1
                    while count < BATCH_SIZE:
                        try:
                            record = _general_queue.get_nowait()
                        except asyncio.QueueEmpty:
                            break
                        if record is None:
                            general_done = True
                            break
                        gf.write(_packer.pack(record))
                        count += 1

            if not trades_done:
                record = await _trades_queue.get()
                if record is None:
                    trades_done = True
                else:
                    tf.write(_packer.pack(record))
                    count = 1
                    while count < BATCH_SIZE:
                        try:
                            record = _trades_queue.get_nowait()
                        except asyncio.QueueEmpty:
                            break
                        if record is None:
                            trades_done = True
                            break
                        tf.write(_packer.pack(record))
                        count += 1

            now = time.monotonic()
            if now - last_flush >= FLUSH_INTERVAL:
                gf.flush()
                tf.flush()
                last_flush = now

        gf.flush()
        tf.flush()