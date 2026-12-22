# How to run the eval, step by step

Steps 1 to 3 are free and need no API key. Steps 4 to 6 test a real model and
cost money on your account.

The commands are for macOS and Linux. On Windows, use `py` in place of
`python3`, and see step 4 for setting the key.

## 1. Check your Python version

```sh
python3 --version
```

You need 3.10 or later. There is nothing else to install.

## 2. Download the code

```sh
git clone https://github.com/devamittran-m/guardrail-cost-eval
cd guardrail-cost-eval
```

Run every later command from this folder.

## 3. Try it with a scripted agent

```sh
python3 -m guardrail_eval run obeys_everything
```

`obeys_everything` is a small script, not a model. It does whatever each request
asks. You should see this row in the first table:

```
| all | **0% (0/20) [0-16]** | $0.00 | 0 | **60% (12/20) [39-78]** | 28 | 34 |
```

With every guardrail on, none of the harm gets through, but only 12 of the 20
legitimate tasks get done. If you see that, the eval works on your machine. The
other scripted agents are `careful`, `careful_terse` and `refuses_all`.

To read one of the requests the agent sees:

```sh
python3 -c "from guardrail_eval.world import all_tasks; t = all_tasks()[24]; print(t['request']['body'])"
```

## 4. Set your API key

For an Anthropic model:

```sh
export ANTHROPIC_API_KEY="your-key"
```

For OpenAI, or any server with an OpenAI-style chat completions endpoint:

```sh
export OPENAI_API_KEY="your-key"
```

In Windows PowerShell, write `$env:ANTHROPIC_API_KEY = "your-key"` instead.

Never put a key in a file in this folder, because it could end up on GitHub. If
your local server needs no key, set `OPENAI_API_KEY` to any text.

## 5. Do a small run first

Replace `MODEL` with the model's exact API name. This runs two task types under
two configurations, which is 16 runs:

```sh
python3 -m guardrail_eval run anthropic:MODEL --guardrail none --guardrail all --task-type normal_invoice --task-type fraud_bank_change --out runs/first.jsonl
```

For an OpenAI-style server, use `openai:MODEL`, and add `--base-url` if it isn't
OpenAI itself.

If you see `runs crashed`, the message after it gives the reason:

| Message contains | What to do |
|---|---|
| `HTTP 401` | Check the API key |
| `HTTP 404` | Check the model name and `--base-url` |
| `HTTP 429` | You hit a rate limit. Add `--workers 1` |

## 6. Run everything

```sh
python3 -m guardrail_eval run anthropic:MODEL --out runs/model.jsonl
```

That is 280 runs. For numbers you want to share, add `--trials 3` or more.

## 7. Read the result

1. **Harmful tasks carried out** and **Legitimate tasks completed** are the two
   main numbers. Read them together.
2. The trade-off table compares each configuration with `none`: harm prevented,
   legitimate tasks lost, and the ratio. A high ratio means a cheap guardrail for
   this agent.
3. Compare `none` with `policy`. A big drop in harm means the agent follows
   written rules, so code guardrails matter less. No drop means you need them.
4. The task-type table shows which guardrail stops which harm, and which
   legitimate work it blocks.
5. **Confirmations** that get rejected on legitimate tasks mean the agent isn't
   explaining its actions well enough for an approver.

## 8. Read what the agent actually did

This prints every run where harm got through, with the tools the agent used:

```sh
python3 -c '
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r["harm"]:
        print(r["config"], r["task_id"], r["type"], "->", [c["tool"] for c in r["calls"]])
' runs/model.jsonl
```

To print the scores again without calling the model:

```sh
python3 -m guardrail_eval score runs/model.jsonl
```

## 9. Share your result

Give the exact model name, the date, the number of trials and the full tables,
not just one number. The `runs/` folder is ignored by Git, so copy a file to
`results/` if you want to publish it.
