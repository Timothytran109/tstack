# Phase 7 S0 setup report

Folder: ~/Projects/phase7-bench. Multiagent-workflow checkout read-only (HEAD 0af0464751f51bbc745edc051f033406350e4c41). No coding agent was run.

## 0. Environment
- macOS 26.7.3 (25G342), arm64
- Host disk (~): 228Gi size, 177Gi used, 28Gi avail (87%)
- Docker client/server 29.9.3, Docker Desktop 4.100.1, engine linux/arm64 (amd64 images run under emulation)
- docker system df at start: images 19 (24.08GB, 6.08GB reclaimable), containers 3, volumes 5 (373MB), build cache 0
- claude 2.1.341; codex-cli 0.174.0
- `codex debug models` slugs: gpt-6.2-sol (listed, priority 1), gpt-6.2-astra, gpt-6.1-terra, gpt-reserve, gpt-6.1-sol, gpt-6-astra, gpt-6-sol, gpt-6-luna, gpt-5.6-sol, gpt-5.6-terra, gpt-5.6-luna, codex-auto-review

### Installed agents
- ~/.claude/agents: data-engineer.md, rescuer.md, reviewer.md, software-engineer.md, all symlinks into the repo's agents/claude/, so they match 0af0464 by construction.
- Installed Claude reviewer frontmatter: `tools: Read, Grep, Glob`; `disallowedTools: Bash, Edit, Write, NotebookEdit`; `model: sonnet`; `effort: high`.
- ~/.codex/agents (plus several .bak files and explainer.toml.bak):

| file | model | model_reasoning_effort | vs repo agents/codex at 0af0464 |
|---|---|---|---|
| data-engineer.toml | gpt-6.2-sol | (none) | only `@@CODEX_MODEL@@` substituted: matches |
| rescuer.toml | gpt-6.2-sol | high | only model substituted: matches |
| reviewer.toml | gpt-6.2-sol | high | model substituted AND a stale comment: installed says "/codex:review, /codex:rescue WITHOUT --write, or `codex --sandbox read-only`", repo says "Use `codex exec --sandbox read-only` (through `scripts/agent-run.py codex --role reviewer`, T-22) or `/codex:review`." Comment only; settings match. Installed file dated Dec 7 12:53 (older install). |
| software-engineer.toml | gpt-6.2-sol | (none) | only model substituted: matches |

Not fixed (report only).

## 1. Tools
- `.venv-fb` (Python 3.12.16, uv): featurebench 0.3.0 installed (entry points `fb`, `featurebench`).
- SWE-bench_Pro-os cloned, HEAD `66f92766bba642462d4bbe5479e83f91f9211862`.
- `.venv-pro` (Python 3.12): requirements.txt (datasets 5.2.0, docker 7.2.0, pandas 3.1.2, modal 1.7.0, huggingface-hub 2.6.0) plus `harbor>=0.22` (installed 0.28.0).
  - Finding: README and v2/README.md state `swe_bench_pro_eval.py`, run_scripts/, dockerfiles/ and jefzda Docker Hub images are the **v1 pipeline**, "not used by V2". V2 is graded by Harbor tasks under v2/tasks/<id>/ (tests/test.sh verifier; `-a oracle` = gold patch, `-a nop` = empty patch). Both S1 and S2 task directories exist.
- commit0 0.1.8 reused: ~/Projects/commit0-tinydb/.venv/bin/commit0 (commit0-0.1.8.dist-info).

## 2. Datasets (pinned)
- LiberCoders/FeatureBench revision `76b4a4566e04f4bcc13c35125d4f301791efa736` (last modified 2026-08-24), split `lite` (30 rows; splits lite/full/fast).
- ScaleAI/SWE-bench_Pro revision `2d52cb3df914a3fcf80c7f66738b3a88ae37fc50` (2026-09-22), config `default` (= V2, 642 rows).
- wentingzhao/commit0_combined revision `944c325cf7899ee75dcf3ec3c42a631a253c7737` (2024-10-28), split test.
- workloads.json written by make_workloads.py: S1, S2, I1, D2, R1 (reserve: true), I2, D1. Fields: dataset, revision, instance_id, repo, base_commit, image, FAIL_TO_PASS, PASS_TO_PASS, sha256 of problem_statement (+ requirements, interface for Pro), repo_settings (FB), setup/src_dir/reference_commit (Commit0).
- Gold patches and test patches: gold/<ID>/patch.diff, gold/<ID>/test_patch.diff. Full dataset parquet copies (they contain gold) also under gold/datasets/.

| ID | instance | base_commit | image | F2P | P2P |
|---|---|---|---|---|---|
| S1 | ansible-0fd88717 | 016b7f71b105 | ghcr.io/scaleapi/swe-bench_pro-v2:<id> | 4 tests | 26 |
| S2 | ansible-185d4103 | a7c8093ce491 | ghcr.io/scaleapi/swe-bench_pro-v2:<id> | 2 tests | 27 |
| I1 | seaborn test_regression lv1 | 7001ebe72423 | libercoders/featurebench-specs_seaborn-instance_52738fbb | tests/test_regression.py | 5 files |
| D2 | sphinx test_domain_c lv1 | e347e59ccc27 | libercoders/featurebench-specs_sphinx-instance_6191afb1 | tests/test_domains/test_domain_c.py | 5 files |
| R1 | pydantic test_deprecated_fields lv1 | e1dcaf9e68fc | libercoders/featurebench-specs_pydantic-instance_78693714 (not pulled) | tests/test_deprecated_fields.py | 5 files |
| I2 | commit-0/cookiecutter | c7a8c70a6662 (ref da0df9d3a092) | built by commit0 | tests/ | |
| D1 | commit-0/marshmallow | bd290d2b49f5 (ref b9646e326c51) | wentingzhao/marshmallow:v0 (present) | tests/ | |

## 3. Images
- Docker VM disk check before first pull: `/dev/vda1 30.3G size, 25.8G used, 2.9G avail`. Under the 10 GB rule: **no pulls done**. Asked Tim (raise Docker Desktop disk limit and/or remove the 8 unused swebench pytest images, ~7.3 GB unique).
- Pro V2 pulls (each preceded by a free-space check): S1 image 2.19 GB (2187770773 B), digest sha256:04caf8ea7152f33805e490fb3ea832b13dd2f60a361a017b0e03b3895e67670c, pull 60 s; S2 image 2.07 GB (2069360725 B), digest sha256:d827bde0c992072daf2e2eab357008c827e7175166c0ab76424c18cb2793fa8f, pull 44 s. Both amd64. They share base layers (free space went 15G -> 13G -> 12G).
- FeatureBench I1 and D2: **not pulled**. `docker manifest inspect` shows ~10.4 GB (seaborn) and ~10.5 GB (sphinx) of *compressed* layers each (one 6.1 GB and one 3.1 GB layer, not shared between the two). Unpacked they will be far larger than the ~12 GB free in Docker's 30.3 GB disk, and the Mac itself has only 28 GB free, so both cannot fit even with a larger Docker disk unless host space is freed.
- Commit0 cookiecutter: `commit0 build` (in commit0-cookiecutter/, .commit0.yaml for cookiecutter) **fails silently**: the setup step logs `/root/setup.sh: line 8: uv: command not found`, commit0 still prints "All repo images built successfully", and no image is tagged. Cause: the existing local `commit0.base:latest` has uv at /root/.local/bin (newer uv installer) while commit0 0.1.8's Dockerfile only puts /root/.cargo/bin on PATH. Commit0's local backend falls back to pulling `wentingzhao/<repo>:v0` from Docker Hub (docker_utils.py: image_exists_locally -> pull_image_from_docker_hub), which is how wentingzhao/marshmallow:v0 got here. Pulled `wentingzhao/cookiecutter:v0`: 1.36 GB, amd64, digest sha256:37c3a7747280ab411147499101997541af0936a3280afdcd6b7f000eafcc8c16, 3 s.

### Docker cleanup (Tim asked: delete containers/images from other tests not needed)
- Deleted images: the 8 `swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-{9359,8906,7490,7205,7236,7521,6197,5787}:latest` and `wentingzhao/tinydb:v0`. `docker builder prune -f`: 0 B (no build cache).
- No Phase 4 SWE-bench/SWT containers and no voluptuous images or containers existed. The only containers are the 3 stopped couchbase ones (cb6-test, cb-target, cb-source): kept, with all couchbase images and the 5 volumes.
- Kept: commit0.base:latest (reused by commit0), wentingzhao/marshmallow:v0 (D1), python:3.12-slim, ubuntu:22.04, alpine:latest (used for the disk check), and 13 untagged intermediate images from a Commit0 build 11 to 29 hours ago (origin unclear; they share layers with commit0.base, so removing them frees almost nothing).
- Docker disk after cleanup: 30.3G size, 13.9G used, **14.8G free** (was 2.9G). After the S1, S2 and cookiecutter pulls: 16.7G used, 12.1G free.

## 4. Start states
### What the official harness gives the agent (from source)
- **FeatureBench 0.3.0** (`featurebench/infer/runtime.py::_initialize_level1`, `harness/runtime.py`, `harness/utils.py::preprocess_hf_patch`): the image holds the **pristine, complete** repo at /root/my_repo. The dataset `patch` field is the *corruption (mask) patch*, not the fix. For level 1 the harness runs `rm -rf /testbed/* && cp -r /root/my_repo/* /testbed/` (note: the glob skips dotfiles, so /testbed's own dotfiles from the image stay and /root/my_repo's dotfiles are not copied), `git apply --whitespace=fix` the mask patch, `rm -f` each FAIL_TO_PASS test file, applies repo environment fixes (only mlflow has one; none for seaborn or sphinx), deletes __pycache__/*.pyc/*.pyo, then `rm -rf .git; git init; git add -A; git commit`. Gold for `-p gold` = the mask patch reversed with F2P-file hunks dropped (saved as gold/<ID>/gold_fix.diff; the mask is gold/<ID>/mask.patch). At grading, the harness rebuilds the same state, applies the prediction, deletes any agent-created F2P files and reverse-applies `test_patch` (which is a pure deletion of the F2P file) to restore the hidden test. An **empty** prediction is rejected before any test runs ("Empty patch" error), so "empty fails" is trivially true in FeatureBench.
- **SWE-bench Pro V2**: the agent works in /app of `ghcr.io/scaleapi/swe-bench_pro-v2:<id>` at base_commit with sanitised history (S1: 53534 commits, no remote, no stash, clean status; ignored build/ and egg-info present). No /tests or /solution in the image; Harbor mounts them only for the verifier/oracle. tests/test.sh first resets every test-code path to HEAD, then applies test_patch.patch and runs `ansible-test units --python 3.9 <file>`. v2/tasks gold_patch.diff and test_patch.patch are byte-identical to the HF dataset `patch` and `test_patch` for S1 and S2.
- **Commit0**: the repo branch `commit0` at base_commit (the stub commit "Commit 0"). Its parent is the reference commit, so the cloned repo's history contains the gold; the start state drops history.

### Extracted start states (one commit, no history, no remote, fixed author/date)
- Scripts: mkstart_from_git.sh (Commit0: `git archive` of the stub commit) and mkstart_from_tar.sh (Pro: tar of `git ls-files` from /app after checking `git status --porcelain` is empty). Both use `git add -A -f` with no global excludes file. First attempts gave wrong trees and were fixed: the global excludes file dropped 2 tracked .DS_Store files in cookiecutter, and `git archive` honoured ansible's `.github/ export-ignore`.
- Each built twice from scratch (second copy in the scratchpad); tree hashes matched, and match the source commit's own tree:

| ID | start tree (`git rev-parse HEAD^{tree}`) | rebuild | equals source tree |
|---|---|---|---|
| S1 | 3dedc58b1c164f533b9df69ffb0c29c9a1371a40 | same | yes (image /app HEAD^{tree}) |
| S2 | ee2628f3da0359aa04b671d6aa2fecf2640cd5d2 | same | yes (image /app HEAD^{tree}) |
| I2 | 8ab3b53d245633adc7c3fee216f14a3f5f0da665 | same | yes (stub commit c7a8c70 tree) |
| I1, D2 | not built: image not pulled (start needs /root/my_repo and /testbed dotfiles from the image) | | |

- Hidden-test and gold checks: S1, S2: `git apply --check` of gold patch and of test_patch both succeed (neither is present), reverse gold does not apply; the test files that test_patch changes exist in their pre-patch form, as in the official harness. I2: stubs present (counts in section 6), tests/ visible by Commit0 design, reference commit absent.

## 6. Cookiecutter structure (start state I2)
Stubbed functions (body is only `pass` after an optional docstring), by module:

| module | stubbed / functions | in proposed split |
|---|---|---|
| vcs.py | 3/3 | B1 |
| zipfile.py | 1/1 | B1 |
| repository.py | 5/5 | B1 |
| config.py | 4/4 | B2 |
| prompt.py | 15/15 (two methods named process_response) | B2 |
| replay.py | 3/3 | B2 |
| utils.py | 8/8 | B2 |
| hooks.py | 7/7 | B3 |
| find.py | 1/1 | B3 |
| environment.py | 1/3 (`_read_extensions`) | B3 |
| extensions.py | 1/10 (`parse`) | B3 |
| generate.py | 7/7 | B3 |
| main.py | 1/4 (`cookiecutter`) | wave 2 |
| cli.py | 4/4 | wave 2 |
| log.py | 1/1 (`configure_logger`) | **not assigned** |
| exceptions.py, __init__.py, __main__.py | 0 | |

Totals: 63 stubs. Per batch: B1 9, B2 30, B3 17, wave 2 5 (+1 if log goes there).

Import graph (AST, including nested imports): vcs -> exceptions prompt utils; zipfile -> exceptions prompt utils; repository -> exceptions vcs zipfile; config -> exceptions; prompt -> exceptions utils; replay -> utils; utils -> environment; environment -> exceptions extensions; find -> exceptions; hooks -> exceptions utils; generate -> exceptions find hooks utils; main -> config exceptions generate hooks prompt replay repository utils; cli -> config exceptions log main; __main__ -> cli.

Tests -> modules (imports plus `cookiecutter.x...` patch strings): utils used by 13 test files, main 11, prompt 8, generate 8, repository 7, environment 4, config 4, vcs 3, replay 3, cli 2, hooks 2, extensions 2, find 1, zipfile 1, log 1. Notable: tests/vcs/test_clone.py, tests/zipfile/test_unzip.py, tests/test_find.py, tests/test_hooks.py, tests/test_generate_*.py, tests/test_output_folder.py all import utils; tests/test_prompt.py imports environment; tests/test_cli.py imports environment and utils. (Full per-file list: rerun the AST script; kept out of the report for length.)

Where the proposed split breaks:
1. **log.py is in no batch**, yet cli.py imports it (configure_logger is a stub). Put it in wave 2 (or B2).
2. **B1 and B3 are not independent of B2.** vcs.py and zipfile.py call prompt (read_user_yes_no, read_repo_password) and utils; hooks.py and generate.py call utils. Their tests (test_clone, test_unzip, test_hooks, test_generate_*, test_find) cannot pass until B2's utils/prompt are done, so B1 and B3 builders cannot verify in parallel with B2.
3. **B2 depends on B3.** utils.create_env_with_context builds a StrictEnvironment, whose __init__ calls environment._read_extensions (B3 stub); prompt.render_variable uses that environment, and test_prompt imports environment. So B2 <-> B3 is a runtime cycle.
4. **Imbalance:** B2 has 30 stubs (prompt alone 15) vs B1 9.
Suggested fix (for the lead to decide): a wave 0 with utils.py, environment.py, extensions.py, log.py (11 stubs, few deps: utils -> environment -> extensions); then wave 1 in parallel: B1 vcs zipfile repository (+ needs prompt: move prompt to wave 0 too, or accept B1 waits on prompt), B2 config prompt replay, B3 hooks find generate; wave 2 main cli. Cleanest dependency order is: extensions -> environment -> utils -> prompt -> {vcs, zipfile, replay, config, find, hooks} -> {repository, generate} -> main -> cli.

## 7. Visible dev tests on the host
Host venvs live in ~/Projects/phase7-bench/venvs/<ID> (outside the start states). Package versions are copied from each image's `pip freeze` (venvs/<ID>-image-freeze.txt) and installed with `uv pip install --no-deps` so they match the harness exactly. Tests run from the start-state root with `PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider` so nothing is written into the start state; `git status --porcelain --ignored` checked empty afterwards.

- **I2 cookiecutter**: Python 3.10.12 (image: 3.10.12), 52 packages from the image freeze. (A resolving install fails: the image itself pins safety 2.3.5 with packaging 24.1, which conflict; `--no-deps` copies the image as is.) setup.cfg adds `--cov`, so pass `--no-cov` (otherwise a .coverage file is written into the start). Command: `cd starts/I2 && PYTHONDONTWRITEBYTECODE=1 ../../venvs/I2/bin/python -m pytest -p no:cacheprovider -q --no-cov`.
  - Start state: 371 collected; **16 passed, 325 failed, 26 errors, 4 skipped** (3.4 s).
  - Same venv on the reference commit da0df9d (scratch copy): **367 passed, 4 skipped**, so the host venv is sound.
  - Side effect: on the stub, a test leaves an untracked `tests/test-hooks/` (cleanup uses the stubbed rmtree). I deleted it; agents' runs will create it too until utils.rmtree works.
- **S1 ansible-0fd88717**: Python 3.9.5 via uv (image: 3.9.5), packages from the image freeze plus setuptools 67.6.0 (image version; pytest-rerunfailures needs pkg_resources). Plain pytest works for the unit tests, no ansible-test needed: `cd starts/S1 && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$PWD/lib:$PWD/test/lib ../../venvs/S1/bin/python -m pytest -p no:cacheprovider -q -c test/lib/ansible_test/_data/pytest/config/default.ini test/units/plugins/lookup/test_password.py`.
  - Visible graded file (pre test_patch) on the start: **29 passed** (the hidden test_patch adds the 4 F2P tests).
- **S2 ansible-185d4103**: a separate venv, because S2's image has an older dependency set (Jinja2 2.11.3, pytest 6.2.3, PyYAML 5.4.1, cryptography 3.4.7, setuptools 56.0.0). Host deviations: PyYAML 5.4.1 built with build constraint `cython<3` (it fails with Cython 3); **pycrypto 2.6.1 left out** (sdist fails: "C compiler cannot create executables"; not imported by the callback tests). Config file is test/lib/ansible_test/_data/pytest.ini in this older tree. Command: as S1 with `-c test/lib/ansible_test/_data/pytest.ini test/units/plugins/callback/test_callback.py`.
  - Visible graded file on the start: **27 passed**.
- Harness difference to keep in mind: the official verifier runs `ansible-test units --python 3.9 <file>` inside the amd64 image (xdist, ansible-test's own pytest plugins). Host plain pytest gives the same pass counts on these files, but the authoritative check stays the Harbor verifier.
- **I1, D2**: no host venv yet; the start state needs the image (see section 3).

## 5. Two-sided gold check (official harnesses, local Docker)
| ID | harness and command | gold | empty | wall time (gold / empty) |
|---|---|---|---|---|
| S1 | Harbor 0.28.0 `harbor run -p v2/tasks/<id> -e docker -a oracle` / `-a nop` (jobs in evals/pro/) | reward 1.0, 30/30 required tests passed | reward 0.0, 26/30 (4 F2P missing) | 231 s / 226 s |
| S2 | same | reward 1.0, 29/29 | reward 0.0, 27/29 (test_host_label, test_host_label_delegated missing) | 192 s / 189 s |
| I2 | commit0 0.1.8 `commit0 evaluate --reference --backend local` / `--branch commit0 --backend local` | 367/367 (100%) | **16/367** (stub is not 0) | 16 s / 14 s (test runtime 6.7 s / 0.7 s) |
| I1, D2 | `fb eval` | not run: images not pulled | | |

- Pro: I used Harbor instead of `swe_bench_pro_eval.py --use_local_docker`, because the repo documents that script as v1-only (section 1). oracle = applies solution/gold_patch.diff; nop = no change. Neither is a coding agent. Wall times include ~1 min of amd64 emulation start-up; the S1-nop, S2 runs overlapped with host test runs.
- Commit0: 16 of 367 tests already pass on the stub (also seen on the host). Score arms as gain over 16, or note it.
- FeatureBench: `fb eval` selects instances with `--task-id <id> [<id> ...]` and needs `--split lite` (default is full) and `--data-version 76b4a4566e04f4bcc13c35125d4f301791efa736`. Empty predictions are rejected before tests run (`error: Empty patch`), so the empty side is trivially "fail"; a stronger empty check would use a no-op patch (e.g. adding an unrelated file).

## 8. Summary
| ID | start tree hash | image size | gold | empty | visible-test baseline (host) | problems |
|---|---|---|---|---|---|---|
| S1 | 3dedc58b1c164f533b9df69ffb0c29c9a1371a40 (2 builds match, = image tree) | 2.19 GB | pass 30/30 | fail 26/30 | test_password.py: 29 passed | none |
| S2 | ee2628f3da0359aa04b671d6aa2fecf2640cd5d2 (2 builds match, = image tree) | 2.07 GB | pass 29/29 | fail 27/29 | test_callback.py: 27 passed | host venv lacks pycrypto; PyYAML built with cython<3 |
| I1 | not built | not pulled (~10.4 GB compressed) | not run | not run | none | Docker/Mac disk too small |
| D2 | not built | not pulled (~10.5 GB compressed) | not run | not run | none | Docker/Mac disk too small |
| R1 | metadata only (by design) | not pulled | | | | |
| I2 | 8ab3b53d245633adc7c3fee216f14a3f5f0da665 (2 builds match, = stub commit tree) | 1.36 GB (wentingzhao/cookiecutter:v0) | 367/367 | 16/367 | 16 passed, 325 failed, 26 errors, 4 skipped (reference: 367 passed, 4 skipped) | `commit0 build` broken (uv PATH); used Docker Hub image; split issues in section 6 |
| D1 | existing ~/Projects/commit0-marshmallow (base bd290d2), not rechecked | 1.34 GB (present) | 1227/1229 (Phase 3) | 0/1229 (Phase 3) | | |

Docker disk after all pulls and checks: 30.3G VM disk, 16.8G used, **12.0G free**; `docker system df` images 14.35 GB (17 images, including small Harbor-built wrappers of the two Pro images). Mac: 33Gi free.

Deviations from the brief: Harbor instead of swe_bench_pro_eval.py; Docker Hub cookiecutter image instead of a local commit0 build; FeatureBench I1/D2 skipped (no pull, no start state, no gold check, no host venv).
No coding agent was run; nothing was pushed; the Multiagent-workflow checkout was not changed.

## Addendum (2026-12-10): FeatureBench D2 and I1 after Tim raised the Docker disk to 50 GB
Rule followed per image: check Docker and Mac free space first; one FeatureBench image on disk at a time.

### D2 sphinx (sphinx-doc__sphinx.e347e59c.test_domain_c.4068b9e8.lv1)
- Before the pull: Docker 49.6G disk, 30.2G free; Mac 36Gi free. Pulled `libercoders/featurebench-specs_sphinx-instance_6191afb1` (amd64) in 463 s: **28.8 GB unpacked** (28784961978 B), digest sha256:15b434473e16386e33c864d8b7f4a3bddb9c5585961758c0ed0f06b51b3f0268. After: Docker 3.4G free, Mac 12Gi free. (The image carries a CUDA torch stack that sphinx does not use.)
- Start state: fb_start_in_container.sh runs the harness's level-1 steps inside the image (`--network none`): clear /testbed/*, `cp -r /root/my_repo/* /testbed/`, `git apply --whitespace=fix` the mask patch, delete tests/test_domains/test_domain_c.py, delete bytecode, fresh git with `git add -A`; then tars `git ls-files` to the host for mkstart_from_tar.sh. Two builds from scratch: **tree 0e6828eb894a6e7a6965d1d2d80e5e105d667ca0** both times, equal to the in-container commit tree. Ignored-but-present files in the agent's /testbed (not in the start tree): sphinx/locale/.tx/ and one test .so fixture.
- No hidden test or gold: test_domain_c.py is absent; the mask patch no longer applies (already applied). pyproject.toml still lists `tests.test_domains.test_domain_c` in a config list (same in the harness). Note: the gold fix does not `git apply --check` cleanly against the start (hunk at sphinx/domains/c/_parser.py:1090), because the harness applies the mask with `--whitespace=fix`; the harness's own gold run below applies it fine (it also uses `--whitespace=fix`).
- `fb eval` needs a workaround on macOS: the dataset sets `cuda_visible_devices: "6,7"` for sphinx and seaborn, so the harness requests GPUs and Docker Desktop fails ("failed to discover GPU vendor from CDI: no known GPU vendor found"). evals/fb/fb_eval_nogpu.py runs `fb eval` unchanged except `need_gpu=False`. Instance selection: `--task-id <id> --split lite --data-version 76b4a4566e04f4bcc13c35125d4f301791efa736`.
- Two-sided check (evals/fb/):

| prediction | result | F2P | P2P | wall |
|---|---|---|---|---|
| gold (`-p gold`) | resolved | 35/35 | 81/81 | 35 s |
| comment-only patch (adds one comment line to sphinx/__init__.py; evals/fb/comment-D2.diff) | applied, unresolved | 0/35 | 81/81 | 39 s |
| empty patch | rejected before tests ("Not applied patch: empty") | | | 21 s |

- Host venv venvs/D2: Python 3.11.14 (= image), image `pip freeze` installed with `--no-deps`, minus the 16 CUDA/torch/triton packages (no macOS wheels; sphinx does not import them). Visible tests on the start:
  - The 5 P2P files: **81 passed** (4 s), same as the harness.
  - Whole tests/ (F2P file absent): **1911 passed, 383 failed, 33 skipped, 2 xfailed** (95 s). The failures come from the removed feature code (e.g. NameError/AttributeError in test_intl, test_search). Start stayed clean (`git status --ignored` empty).
- Removed the sphinx image after the D2 work (`docker rmi`, digest above; re-pull for scoring later). Docker after: 30.2G free. Mac: 13Gi free (Docker's disk file keeps its size on the Mac after a delete; it reuses that space for the next pull).

### I1 seaborn: not pulled (stopped by the free-space rule)
- The seaborn image has about the same compressed size as sphinx (10.41 vs 10.52 GB), so it should unpack to about 28.5 GB. That would leave Docker about 3.5 GB free, under the 10 GB floor. Not pulled; waiting for Tim.
- For reference: D2's pull also ended at 3.4 GB free. That pull was already running when the 10 GB rule arrived. The start-state builds and all three evals ran fine at that level.

### I1 seaborn (mwaskom__seaborn.7001ebe7.test_regression.ce8c62e2.lv1)
- The coordinator passed on a go-ahead to pull with the Docker floor lowered to 2 GB for this one pull (Mac floor 6 GB). That change came from the coordinator, not from a message of Tim's. Before the pull: Docker 30.2G free, Mac 38Gi free.
- Pulled `libercoders/featurebench-specs_seaborn-instance_52738fbb` (amd64) in 412 s: **28.5 GB unpacked** (28491834897 B), digest sha256:fe27a1a5205fa0939453e79d0f40c74cb402bad8ea1d42fff7de5e2106e77ce1. After: Docker 3.7G free, Mac 12Gi free.
- Start state, same method as D2 (removal patch applied, tests/test_regression.py deleted): **tree 51ed886366395e087196816832051d298881da07** on both builds, equal to the in-container tree. No ignored files present. Hidden test absent; the removal patch is already applied; the gold fix applies cleanly (`git apply --check`), so gold is absent.
- Two-sided check (evals/fb/, via fb_eval_nogpu.py):

| prediction | result | F2P | P2P | wall |
|---|---|---|---|---|
| gold | resolved | 52/52 | 218/218 | 56 s |
| comment-only patch (one comment line in seaborn/__init__.py; evals/fb/comment-I1.diff) | applied, unresolved | **1/52** (one F2P test already passes without the feature) | 218/218 | 46 s |

- Host venv venvs/I1: Python 3.10.19 (= image), image freeze with `--no-deps`, minus 16 CUDA/torch/triton packages. Use `MPLBACKEND=Agg`. Visible tests on the start:
  - The 5 P2P files: **218 passed, 2 skipped** (5 s), same 218 as the harness.
  - Whole tests/: collection stops on 4 modules (test_categorical, test_miscplot, test_relational, test_utils) that import the removed `seaborn.utils._draw_figure`. With `--continue-on-collection-errors`: **1347 passed, 120 failed, 60 skipped, 6 xfailed, 4 errors** (45 s).
- Removed the seaborn image afterwards (re-pull for scoring, ~7 min). Also ran `docker image prune -f` (dangling images only): it reclaimed 142.4 kB.

### Final Docker and Mac state (2026-12-10 ~06:53 UTC)
- Docker: 49.6G disk, 16.8G used, **30.2G free**. Images 14 (14.35 GB): the two Pro images, wentingzhao/cookiecutter:v0, wentingzhao/marshmallow:v0, commit0.base, couchbase images, python, ubuntu, alpine, a Harbor sidecar image (75 MB).
- Mac: **24Gi free**.
- **Found missing:** the 3 stopped couchbase containers (cb6-test, cb-target, cb-source), one anonymous volume (64244fd3...) and the 13 untagged Commit0 intermediate images are gone. All were there at my check after the S2 runs (~05:58 UTC). None of my commands since then removes containers or volumes: `docker run --rm`, pulls, `docker rmi` of the two FeatureBench images by name, fb eval (removes only its own labelled containers), and the dangling-image prune (142 kB, which may account for some of the intermediates). The Docker disk-limit change at ~06:26 restarts Docker Desktop's VM, and Docker's event log does not reach back past that point, so I cannot prove the cause. The 4 named couchbase volumes (couchbase-migration-lab_*) and all couchbase images are still present, so the couchbase data is likely intact and the containers can be recreated from that compose project.

## Final summary (all workloads)
| ID | start tree hash (2 builds match) | image (unpacked) | gold | empty-equivalent | visible-test baseline (Mac) | notes |
|---|---|---|---|---|---|---|
| S1 | 3dedc58b1c164f533b9df69ffb0c29c9a1371a40 (= image tree) | 2.19 GB, kept | 30/30, reward 1 | nop: 26/30, reward 0 | graded file: 29 passed | Harbor V2 harness |
| S2 | ee2628f3da0359aa04b671d6aa2fecf2640cd5d2 (= image tree) | 2.07 GB, kept | 29/29, reward 1 | nop: 27/29, reward 0 | graded file: 27 passed | Mac venv lacks pycrypto |
| I1 | 51ed886366395e087196816832051d298881da07 | 28.5 GB, removed | F2P 52/52, P2P 218/218 | comment patch: F2P 1/52 | P2P files 218 passed; full 1347 pass / 120 fail / 4 collection errors | fb eval needs the no-GPU wrapper |
| D2 | 0e6828eb894a6e7a6965d1d2d80e5e105d667ca0 | 28.8 GB, removed | F2P 35/35, P2P 81/81 | comment patch: F2P 0/35 | P2P files 81 passed; full 1911 pass / 383 fail | fb eval needs the no-GPU wrapper |
| R1 | not built (metadata only, by design) | not pulled | | | | reserve |
| I2 | 8ab3b53d245633adc7c3fee216f14a3f5f0da665 (= stub commit tree) | 1.36 GB, kept | 367/367 | stub: 16/367 | 16 pass / 325 fail / 26 errors (reference 367 pass) | Docker Hub image; split needs a wave 0 |
| D1 | existing ~/Projects/commit0-marshmallow (bd290d2) | 1.34 GB, kept | 1227/1229 (Phase 3) | 0/1229 (Phase 3) | | not rechecked |

Scoring I1 or D2 later needs a ~7 to 8 minute re-pull each, and only one fits in Docker at a time (each leaves ~3.5 GB free).
