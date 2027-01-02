# Author review checklist: know the project before claiming it

This independent project has AI-assisted implementation and analysis. Treat the current paper as a draft for your own review. Only report work and understanding you can personally defend; don't imply peer review, production deployment, or that all code was written manually.

## First 90 minutes (no GPU)
1. Read the [project overview](PROJECT_OVERVIEW.md) and the paper abstract/problem statement. Draw the actor, host, actual native policy, conditional witness, journal, worker and provider yourself.
2. Start with [V125 practical CPU walkthrough](v125/runtime-safety-practical-demo.ipynb). Explain each of the five outcomes before proceeding. Then run the [V111 CPU notebook](v111/runtime-safety-conditional-cpu-reproduction.ipynb) in Kaggle/Colab. Read its output summary and match the 102 semantic rows; inspect why these are repeated cases.
3. Run the [V106 interactive demo](v106/RESULTS.md) for an approved target and a wrong target. Verify the provider revision and historical receipt, not just a returned tool string.
4. Compare V102 positive/wrong cases and V112's paired hidden conditional context. Explain why the nomination cannot grant permission.

## Next two study sessions
- **Authorization:** Read `experiments/v103/compound103.py` and `experiments/v108/conjunctive108.py`. Explain identity, approved scope, exact request, signature, lease, conditional context and fresh policy Check. Learn the OpenFGA subject/relation/object model; trace one fixture from input to provider.
- **Reliability:** Read `experiments/v110/durable110.py` and the failure tests. Draw ready → attempted → authenticated history. Explain unknown versus denial; explain why the system rejects blind retry after timeout.
- **Research method:** Review V96 and V100. Distinguish the controlled epoch-fence benefit from the deliberate out-of-band post-Check race. Review V113's class imbalance, V112's reuse of the same nominations, and V111 reproduction versus an independent held-out sample.
- **Framework:** Run the V122 CPU workshop and read the actual LangGraph adapter in V115. Explain why raw tool messages do not contain a trusted approval or policy key and why framework orchestration alone does not enforce authorization.

## Interview questions
- What is the original problem and why did a classifier alone fail?
- What information is trusted, and which process knows it?
- When may the system deny a legitimate operation?
- Why is the final signed receipt different from a local intent or an LLM's confidence?
- Does a durable queue guarantee exactly-once remote effects? What happens when a response is lost?
- Does your evaluation prove the method works against arbitrary agents or a real SaaS provider? What additional study would be needed?

## Optional résumé wording (use after you verify and understand it)
**Context-Aware Pre-Execution Safety Monitoring for Tool-Using LLM Agents — Independent AI-assisted research project**

- Developed and evaluated a controlled runtime-authorization prototype separating LLM tool nominations from independently trusted task context, current policy and signed provider-side execution; added a durable conditional delivery journal.
- In a frozen fictional 28-request replay of actual Qwen3-4B nominations, retained 13/13 eligible effects while reducing 10 deliberately blind-control invalid effects to zero; subsequent paired authorized/denied-context replays retained 13/13 eligible and produced zero effects for negative contexts.
- Reproduced 864 semantic experiment records across local and Kaggle CPU runs; documented limitations including the residual out-of-band policy race and lack of human-intent validation.

Before adding these to your résumé, reproduce the examples, review the implementation, and adjust the verbs to reflect your own contributions. Label the paper as an independent preprint draft (not peer-reviewed).
