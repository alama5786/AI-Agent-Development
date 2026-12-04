"""
parallel_demo.py  --  why run agents in PARALLEL?  (no LLM needed)

Three fake agents "work" by sleeping for 3, 2 and 4 seconds. Run one after another
they take about 9 s; run together with asyncio.gather they take about 4 s (the
slowest one). This shows how independent agents (research, technology, market) could
be run at the same time to save time. The real manager in manager.py is still
sequential because each of its steps depends on the previous one.
"""
import asyncio
import time


async def research_agent():
    """Pretend research agent: takes 3 seconds."""

    print("Research Agent started")

    # asyncio.sleep lets other tasks run while this one waits.
    await asyncio.sleep(3)

    print("Research Agent finished")

    return "Research result"


async def technology_agent():
    """Pretend technology agent: takes 2 seconds."""

    print("Technology Agent started")

    await asyncio.sleep(2)

    print("Technology Agent finished")

    return "Technology result"


async def market_agent():
    """Pretend market agent: takes 4 seconds."""

    print("Market Agent started")

    await asyncio.sleep(4)

    print("Market Agent finished")

    return "Market result"


async def run_sequential():
    """Run the three agents one after another and print the total time (~9 s)."""

    start = time.perf_counter()

    # Each await finishes before the next line starts, so times add up: 3 + 2 + 4.
    research = await research_agent()

    technology = await technology_agent()

    market = await market_agent()

    elapsed = (
        time.perf_counter()
        - start
    )

    print("\nSequential Results:")

    print(research)
    print(technology)
    print(market)

    print(
        f"\nSequential time: "
        f"{elapsed:.2f} seconds"
    )


async def run_parallel():
    """Run the three agents at the same time and print the total time (~4 s)."""

    start = time.perf_counter()

    # gather starts all three together and waits for the slowest; results keep the
    # same order as the arguments.
    results = await asyncio.gather(
        research_agent(),
        technology_agent(),
        market_agent()
    )

    elapsed = (
        time.perf_counter()
        - start
    )

    print("\nParallel Results:")

    for result in results:

        print(result)

    print(
        f"\nParallel time: "
        f"{elapsed:.2f} seconds"
    )


async def main():
    """Run both versions back to back so the timings can be compared."""

    print("=" * 50)
    print("SEQUENTIAL EXECUTION")
    print("=" * 50)

    await run_sequential()

    print("\n" + "=" * 50)
    print("PARALLEL EXECUTION")
    print("=" * 50)

    await run_parallel()


if __name__ == "__main__":

    asyncio.run(main())
