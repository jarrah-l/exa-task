# Multi-hop graph queries

`multihop.jsonl` holds 120 queries (6 templates x 20) that each need 2-3 relationship hops beyond the
result entity, e.g. "C-level executives at companies founded by ex-Apple employees"
(person -> employer -> founder -> past employer). `generate.py` computes truth exactly from the raw
dataset with code, using structured fields only (see its docstring for the founder and C-level
definitions). Splits are frozen 30/70 train/held-out per template; tune on train, report held-out.

| template | target | hops | shape |
|---|---|---|---|
| people_at_alumni_founded | person | 3 | works at C; C founded by ex-X |
| execs_at_alumni_founded | person | 3 | C-level at C; C founded by ex-X |
| people_alongside_ex | person | 3 | works at C; C employs an ex-X; not ex-X themselves |
| companies_alumni_founded | company | 2 | a founder used to work at X |
| companies_exec_school | company | 2 | a current C-level exec studied at S |
| companies_staff_school_and_ex | company | 2 | one current employee studied at S and used to work at X |

    python evals/multihop/generate.py <dir with people_sf_5k.jsonl, companies_sf_5k.jsonl>
    python evals/multihop/run.py --endpoint http://localhost:8000/search --name <run> [--split heldout]
