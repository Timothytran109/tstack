import json, hashlib, pandas as pd, os
H=lambda s: hashlib.sha256((s or "").encode()).hexdigest()
FBREV="76b4a4566e04f4bcc13c35125d4f301791efa736"; PROREV="2d52cb3df914a3fcf80c7f66738b3a88ae37fc50"; C0REV="944c325cf7899ee75dcf3ec3c42a631a253c7737"
fb=pd.read_parquet("gold/datasets/fb-lite.parquet"); pro=pd.read_parquet("gold/datasets/pro-default.parquet"); c0=pd.read_parquet("gold/datasets/commit0-combined.parquet")
def L(x):
    if isinstance(x,str):
        try: return json.loads(x)
        except Exception: return x
    return list(x)
W=[]
for wid,iid in [("S1","instance_ansible__ansible-0fd88717c953b92ed8a50495d55e630eb5d59166-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5"),("S2","instance_ansible__ansible-185d41031660a676c43fbb781cd1335902024bfe-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5")]:
    r=pro[pro.instance_id==iid].iloc[0]
    os.makedirs(f"gold/{wid}",exist_ok=True)
    open(f"gold/{wid}/patch.diff","w").write(r.patch); open(f"gold/{wid}/test_patch.diff","w").write(r.test_patch)
    W.append(dict(id=wid,dataset="ScaleAI/SWE-bench_Pro",config="default",split="test",revision=PROREV,instance_id=iid,repo=r.repo,base_commit=r.base_commit,image=r.docker_image,
      FAIL_TO_PASS=L(r.fail_to_pass),PASS_TO_PASS=L(r.pass_to_pass),selected_test_files_to_run=L(r.selected_test_files_to_run),
      sha256_problem_statement=H(r.problem_statement),sha256_requirements=H(r.requirements),sha256_interface=H(r.interface)))
for wid,iid in [("I1","mwaskom__seaborn.7001ebe7.test_regression.ce8c62e2.lv1"),("D2","sphinx-doc__sphinx.e347e59c.test_domain_c.4068b9e8.lv1"),("R1","pydantic__pydantic.e1dcaf9e.test_deprecated_fields.40a2ec54.lv1")]:
    r=fb[fb.instance_id==iid].iloc[0]
    os.makedirs(f"gold/{wid}",exist_ok=True)
    open(f"gold/{wid}/patch.diff","w").write(r.patch); open(f"gold/{wid}/test_patch.diff","w").write(r.test_patch)
    W.append(dict(id=wid,dataset="LiberCoders/FeatureBench",split="lite",revision=FBREV,instance_id=iid,repo=r.repo,base_commit=r.base_commit,image=r.image_name,
      FAIL_TO_PASS=L(r.FAIL_TO_PASS),PASS_TO_PASS=L(r.PASS_TO_PASS),repo_settings=json.loads(r.repo_settings),sha256_problem_statement=H(r.problem_statement),
      reserve=(wid=="R1")))
for wid,name in [("I2","cookiecutter"),("D1","marshmallow")]:
    r=c0[c0.repo=="commit-0/"+name].iloc[0]
    W.append(dict(id=wid,dataset="wentingzhao/commit0_combined",split="test",revision=C0REV,instance_id=r.instance_id,repo=r.repo,original_repo=r.original_repo,base_commit=r.base_commit,
      reference_commit=r.reference_commit,image=None,FAIL_TO_PASS="all tests under "+r.test["test_dir"],PASS_TO_PASS=[],setup={k:(list(v) if hasattr(v,'tolist') else v) for k,v in r.setup.items()},src_dir=r.src_dir))
json.dump(W,open("workloads.json","w"),indent=1,default=str)
for w in W: print(w["id"],w["instance_id"][:60],w["image"],len(w["FAIL_TO_PASS"]) if isinstance(w["FAIL_TO_PASS"],list) else w["FAIL_TO_PASS"],len(w["PASS_TO_PASS"]))
