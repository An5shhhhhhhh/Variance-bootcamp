# Variance Bootcamp

Free quantitative videos and small tools to help futures prop traders apply a strategy consistently.

## Who it's for

* You trade futures on prop accounts
* You already have a strategy
* You struggle to apply it the same way every time

Not a strategy course, I sell no signals.

## Videos and tools

| Video | Tool | Status | Links |
|---|---|---|---|
| Part 1: You NEED to Learn How to Lose | Prop Survival Simulator | Ready | Video: [VIDEO LINK]<br>[Tool docs](part01_survival_simulator/README.md) |

## Quick start

You need Python 3.

```bash
git clone https://github.com/An5shhhhhhhh/Variance-bootcamp.git
cd Variance-bootcamp
python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd part01_survival_simulator
python run.py                # print results
python run.py --chart all    # save the charts to output/
```

## Disclaimer

* Educational only. Not financial advice.
* Simulations are simplified models, not predictions.
* Reaching a target in a simulation does **not** mean you will receive a payout.
* Futures trading carries a high risk of loss.
* Check your firm's current rules yourself.

## License

[MIT](LICENSE)
