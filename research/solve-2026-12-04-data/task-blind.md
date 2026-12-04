# Task

You are an independent senior quantitative researcher. You review an autonomous paper-trading research lab that is run by an LLM. Work only from the files in this folder.

## The situation
- The owner's requirement is fixed: a strategy must earn **at least +5% per month net return**, proven by an honest forward paper test. Nobody may lower that number.
- Everything else may change: the venue (among those the owner can use: Walt, Binance, Polymarket, Kalshi), the type of strategy, the size of the bank, how often decisions are made, the lab's own rules. Paper only: no real orders.
- After 46 ideas nothing has passed. The owner asks whether the whole project is in vain.

## Your job
Find the path most likely to turn the project into "not in vain": at least one honest pass of the +5% a month return bar within about 6 months. Or show with arithmetic that no such path exists under these constraints.

## Read first
`STATE.md`, `CHARTER.md`, `strategies.md`, `map.md`, `LEARNINGS.md`, `screens-README.md`, and the files in `reports/`.

## Write your answer to `answer.md`, with these five sections
1. **Return on what capital.** On what capital should the +5% a month be measured? Every protocol so far used a fixed bank of $1,000. Does that convention bias the results, and in which direction? Show the arithmetic for strategies 27, 33 and 41 with the numbers in the files.
2. **The arithmetic of the bar.** For each family in `map.md`: the ceiling of the monthly return = gain per turn × turns per month × share of the capital at work × leverage − costs, from the lab's own numbers. Which families can reach +5% a month by construction, and which cannot?
3. **Your top three concrete proposals,** ranked by your probability of an honest pass within 6 months. For each one:
   - the exact rule (what is bought or sold, when, at what price);
   - who pays you, why they keep paying, and one public number that would show they stopped;
   - the venue, the capital needed and the capacity in dollars a month;
   - the expected monthly return, with its arithmetic;
   - the forward test: independent units per day, and the days needed for 80% power at t ≥ 2, by units = ((2.84 × standard deviation ÷ mean)²);
   - your probability of a pass;
   - the single result that would refute it.
4. **What the lab should stop doing.**
5. **What you are not sure of.** Each fact you would verify first, and the public source that settles it.

## Rules for your answer
- Give the source of every number: the file and the section. Where the files hold no number, write "not in the files" and label your own estimate as an estimate.
- Do not soften conclusions. If you think the honest answer is that the project cannot reach the bar, say so and show why.
- Do not use the web, the shell or any other tool besides reading these files and writing `answer.md`.
