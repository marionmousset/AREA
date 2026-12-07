# spikes/ — Proofs of concept

Throwaway experiments used to verify a component or an algorithm before deciding. **Nothing here is part of the product**: it is not built, deployed or maintained by the main stack. Each spike exists to produce evidence cited in a selection document or an ADR.

This folder contains spikes for each technology choices we used: frontend choices with spikes of  React + vite and Vue3 + vite ; databases spikes for postgres, mysql and mongodb ; and backend spikes for laravel and FastAPI.

## Writing a new spike

1. Create `spikes/<topic>/<candidate>/`
2. State the question, the protocol and the timebox before starting.
3. Record what was measured, what went wrong, and the limits of the test.
4. Link the result from the relevant document in `docs/`.

Find more on the result of this study in this wiki of this repository.
