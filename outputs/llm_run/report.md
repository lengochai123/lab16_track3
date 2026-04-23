# Lab 16 Benchmark Report

## Metadata
- Dataset: hotpot_mini.json
- Mode: openai
- Records: 216
- Agents: react, reflexion

## Summary
| Metric | ReAct | Reflexion | Delta |
|---|---:|---:|---:|
| EM | 0.9537 | 0.9815 | 0.0278 |
| Avg attempts | 1 | 1.0463 | 0.0463 |
| Avg token estimate | 659.65 | 725.86 | 66.21 |
| Avg latency (ms) | 2081.36 | 2255.31 | 173.95 |

## Failure modes
```json
{
  "react": {
    "none": 103,
    "wrong_final_answer": 5
  },
  "reflexion": {
    "none": 106,
    "wrong_final_answer": 2
  }
}
```

## Extensions implemented
- structured_evaluator
- reflection_memory
- benchmark_report_json
- mock_mode_for_autograding

## Discussion
Reflexion helps when the first attempt stops after the first hop or drifts to a wrong second-hop entity. The tradeoff is higher attempts, token cost, and latency. In a real report, students should explain when the reflection memory was useful, which failure modes remained, and whether evaluator quality limited gains.
