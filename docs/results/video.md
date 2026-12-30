# Video selection

Run `python -m benchmarks.video` from the repository root. [Full configuration, plans and errors](video.json).

Each setting enumerates 81 tasks. Rates use probability weights. Counts ignore weights. A dash indicates stochastic replies. Utility equals negative expected cost. See [analysis](analysis.md).

| Setting | Policy | Success | Asks/task | Raw asks | Raw errors | Cost | Utility |
|---|---|---:|---:|---:|---:|---:|---:|
| uniform | views | 55.56% | 0.0000 | 0 | 36 | 0.4444 | -0.4444 |
| uniform | majority | 62.96% | 0.0000 | 0 | 30 | 0.3704 | -0.3704 |
| uniform | always | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| uniform | two | 92.59% | 0.6667 | 54 | 6 | 0.1407 | -0.1407 |
| uniform | all | 100.00% | 0.8889 | 72 | 0 | 0.0889 | -0.0889 |
| uniform | gain | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| uniform | utility | 100.00% | 0.8889 | 72 | 0 | 0.0889 | -0.0889 |
| views_heavy | views | 90.00% | 0.0000 | 0 | 36 | 0.1000 | -0.1000 |
| views_heavy | majority | 74.44% | 0.0000 | 0 | 30 | 0.2556 | -0.2556 |
| views_heavy | always | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| views_heavy | two | 98.89% | 0.6667 | 54 | 6 | 0.0778 | -0.0778 |
| views_heavy | all | 100.00% | 0.8889 | 72 | 0 | 0.0889 | -0.0889 |
| views_heavy | gain | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| views_heavy | utility | 96.67% | 0.4444 | 36 | 12 | 0.0778 | -0.0778 |
| moderate_cost | views | 55.56% | 0.0000 | 0 | 36 | 0.4444 | -0.4444 |
| moderate_cost | majority | 62.96% | 0.0000 | 0 | 30 | 0.3704 | -0.3704 |
| moderate_cost | always | 100.00% | 1.0000 | 81 | 0 | 0.4000 | -0.4000 |
| moderate_cost | two | 92.59% | 0.6667 | 54 | 6 | 0.3407 | -0.3407 |
| moderate_cost | all | 100.00% | 0.8889 | 72 | 0 | 0.3556 | -0.3556 |
| moderate_cost | gain | 100.00% | 1.0000 | 81 | 0 | 0.4000 | -0.4000 |
| moderate_cost | utility | 77.78% | 0.2222 | 18 | 18 | 0.3111 | -0.3111 |
| expensive | views | 55.56% | 0.0000 | 0 | 36 | 0.4444 | -0.4444 |
| expensive | majority | 62.96% | 0.0000 | 0 | 30 | 0.3704 | -0.3704 |
| expensive | always | 100.00% | 1.0000 | 81 | 0 | 0.8000 | -0.8000 |
| expensive | two | 92.59% | 0.6667 | 54 | 6 | 0.6074 | -0.6074 |
| expensive | all | 100.00% | 0.8889 | 72 | 0 | 0.7111 | -0.7111 |
| expensive | gain | 100.00% | 1.0000 | 81 | 0 | 0.8000 | -0.8000 |
| expensive | utility | 62.96% | 0.0000 | 0 | 30 | 0.3704 | -0.3704 |
| high_stakes | views | 55.56% | 0.0000 | 0 | 36 | 4.4444 | -4.4444 |
| high_stakes | majority | 62.96% | 0.0000 | 0 | 30 | 3.7037 | -3.7037 |
| high_stakes | always | 100.00% | 1.0000 | 81 | 0 | 0.8000 | -0.8000 |
| high_stakes | two | 92.59% | 0.6667 | 54 | 6 | 1.2741 | -1.2741 |
| high_stakes | all | 100.00% | 0.8889 | 72 | 0 | 0.7111 | -0.7111 |
| high_stakes | gain | 100.00% | 1.0000 | 81 | 0 | 0.8000 | -0.8000 |
| high_stakes | utility | 100.00% | 0.8889 | 72 | 0 | 0.7111 | -0.7111 |
| missing_watch | views | 55.56% | 0.0000 | 0 | 36 | 0.4444 | -0.4444 |
| missing_watch | majority | 62.96% | 0.0000 | 0 | 30 | 0.3704 | -0.3704 |
| missing_watch | always | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| missing_watch | two | 92.59% | 0.6667 | 54 | 6 | 0.1407 | -0.1407 |
| missing_watch | all | 100.00% | 0.8889 | 72 | 0 | 0.0889 | -0.0889 |
| missing_watch | gain | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| missing_watch | utility | 92.59% | 0.6667 | 54 | 6 | 0.1407 | -0.1407 |
| incomplete | views | 55.56% | 0.0000 | 0 | - | 0.4444 | -0.4444 |
| incomplete | majority | 62.96% | 0.0000 | 0 | - | 0.3704 | -0.3704 |
| incomplete | always | 70.37% | 1.0000 | 81 | - | 0.3963 | -0.3963 |
| incomplete | two | 68.89% | 0.6667 | 54 | - | 0.3778 | -0.3778 |
| incomplete | all | 70.37% | 0.8889 | 72 | - | 0.3852 | -0.3852 |
| incomplete | gain | 70.37% | 1.0000 | 81 | - | 0.3963 | -0.3963 |
| incomplete | utility | 65.93% | 0.2222 | 18 | - | 0.3630 | -0.3630 |
| noisy | views | 55.56% | 0.0000 | 0 | - | 0.4444 | -0.4444 |
| noisy | majority | 62.96% | 0.0000 | 0 | - | 0.3704 | -0.3704 |
| noisy | always | 80.00% | 1.0000 | 81 | - | 0.3000 | -0.3000 |
| noisy | two | 77.04% | 0.6667 | 54 | - | 0.2963 | -0.2963 |
| noisy | all | 80.00% | 0.8889 | 72 | - | 0.2889 | -0.2889 |
| noisy | gain | 80.00% | 1.0000 | 81 | - | 0.3000 | -0.3000 |
| noisy | utility | 80.00% | 0.8889 | 72 | - | 0.2889 | -0.2889 |
| correlated | views | 88.89% | 0.0000 | 0 | 36 | 0.1111 | -0.1111 |
| correlated | majority | 90.74% | 0.0000 | 0 | 30 | 0.0926 | -0.0926 |
| correlated | always | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| correlated | two | 98.15% | 0.1667 | 54 | 6 | 0.0352 | -0.0352 |
| correlated | all | 100.00% | 0.2222 | 72 | 0 | 0.0222 | -0.0222 |
| correlated | gain | 100.00% | 1.0000 | 81 | 0 | 0.1000 | -0.1000 |
| correlated | utility | 100.00% | 0.2222 | 72 | 0 | 0.0222 | -0.0222 |
