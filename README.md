# CSE Projects

A collection of computer science projects spanning reinforcement learning and full-stack web development. Each folder is self-contained, with its own README, code, and setup instructions.

## Projects

### SkillSetu

SkillSetu is a learning platform that maps engineering careers to the subjects and subskills they require, then helps students master them. It covers 10 engineering branches and 36 careers.

The current version has its own repository: [voidsyntax-dev/SkillSetu](https://github.com/voidsyntax-dev/SkillSetu) ([live app](https://skillsetu-aevh.onrender.com)). The `SkillSetu/` folder here holds an earlier version.

1. **Career roadmaps:** Each career lists its required skills with importance weights, and a prerequisite graph shows the order to learn them.
2. **Practice:** Adaptive practice, numerical problems, flashcards, timed mock tests and GATE-style mocks.
3. **Mastery tracking:** Scores rise with correct answers and fade on a forgetting curve when a topic is not revisited, which drives a revision queue.
4. **Career outcomes:** A career fit score, gap analysis, proofs of mastery, a public portfolio and a resume generator.
5. **AI mentor (optional):** Claude explains topics and wrong answers, with a built-in offline fallback when no API key is set.

**Stack:** Next.js 16, React 19, TypeScript, Tailwind CSS 4, Prisma with SQLite, Anthropic SDK (optional).

---

### Lunar Lander: Centred Landings with PPO

This project trains a reinforcement learning agent to land a rocket in Gymnasium's continuous Lunar Lander environment. The goal is to touch down at the exact centre of the landing pad, not just anywhere between the flags. A reward-shaping wrapper guides the agent toward the centre during training, while all reported scores come from the unmodified environment, so they are comparable with standard benchmarks.

The workflow runs in stages:

1. **Environment:** Gymnasium's `LunarLander-v3` with continuous controls. The agent observes position, velocity, angle, and leg contact, and controls the main engine and side boosters.
2. **Reward shaping:** A training-only wrapper adds a per-step penalty for horizontal distance from the pad centre, refunds 80% of the fuel cost, and pays a touchdown bonus of up to 150 that is largest at the exact centre.
3. **Training:** PPO from Stable-Baselines3 with default hyperparameters, trained for 1M timesteps.
4. **Checkpoint selection:** Every 50k steps, the agent is evaluated on 20 episodes of the plain environment and the best checkpoint is saved. Early stopping was configured but did not trigger.
5. **Evaluation:** The best checkpoint and the final model are each tested on 200 fixed seeds, measuring reward, solve rate, pad and centre landings, and control effort.
6. **Robustness test:** The evaluation is repeated with wind at three strengths, none of which the agent saw during training.

#### Results (200 seeds, plain environment, no wind)

| Model | Mean reward | Solved (≥ 200) | On pad | On centre |
|---|---|---|---|---|
| Best checkpoint (750k steps) | 217.5 ± 75.7 | 84% | 99/200 | 18/200 |
| Final model (~1M steps) | 222.0 ± 69.5 | 85% | 88/200 | 20/200 |

"On pad" means the lander came to rest within the flags, and "on centre" within a quarter of that width. In strong wind (power 15), the best checkpoint still solves 65% of episodes and lands on the pad in 82 of 200. The final model manages 61% and 62 of 200.

## Repository Structure
```
CSE-Projects/
├── Lunar Lander/    # Notebook, trained PPO models, landing video
├── SkillSetu/       # Earlier version of the web application
├── LICENSE
└── README.md
```

## Requirements

- **Lunar Lander:** Python 3 and SWIG. The Python packages (`gymnasium[box2d]`, `stable-baselines3`, `imageio`, `imageio-ffmpeg`) are installed in the notebook's first cell.
- **SkillSetu:** Node.js 20 or later and npm. An Anthropic API key is optional. Setup steps are in the [standalone repository](https://github.com/voidsyntax-dev/SkillSetu#getting-started).
