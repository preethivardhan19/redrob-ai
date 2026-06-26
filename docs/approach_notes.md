# Approach Notes

## Target Role Interpretation

The JD asks for a founding-team Senior AI Engineer, not a generic AI keyword
match. The strongest candidates should show:

- 5-9 years of applied engineering experience.
- Production retrieval, ranking, search, recommendation, or embeddings systems.
- Product-company judgment and shipped user-facing systems.
- Evaluation literacy: NDCG, MRR, MAP, A/B tests, offline-online correlation.
- Strong Python plus operational ML infrastructure.
- Availability signals that make recruiter outreach realistic.

## Feature Families

1. Title and experience fit.
2. Career-history evidence from actual descriptions.
3. Skill strength using proficiency, duration, endorsements, and assessments.
4. Product-company and industry context.
5. Behavioral availability and recruiter responsiveness.
6. Location/relocation logistics.
7. Trap and risk penalties.

## Design Tradeoffs

The solution avoids hosted LLM calls and large local models during ranking.
That sacrifices some semantic nuance, but it gains reproducibility,
explainability, speed, and compliance with the challenge sandbox constraints.

## Manual Review Readiness

Reasoning strings are generated from the same signals used for ranking. They
name concrete facts such as current title, years of experience, location,
career evidence terms, skills, notice period, and response rate. This reduces
hallucination risk in Stage 4 manual review.
