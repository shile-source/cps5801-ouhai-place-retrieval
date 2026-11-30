# 答辩逐页理解与练习

主文件为英文15页PPT；英文讲稿单独提供。建议先按10分钟练习，若老师要求15分钟，可增加例子和现场演示。不能说你已经读过或掌握了所有内容。

## 第1页

开场说明真实AI模型与用途规则的分工。介绍已有实际结果及限制，不说发明模型或总体准确率已经证明。

预计25秒。依据：docs/FINAL_CONFERENCE_PAPER_20261201.md

## 第2页

核心目的不符应排除，次要偏好未知可保留部分匹配。例子体现产品逻辑，不把常识推断当实地核验。

预计35秒。依据：src/retrieval/recommendation.py

## 第3页

原计划的总体真人效果问题没有完整回答。现在能支持的是明确的工程观察与来源标签诊断，不能把后者改名成真人准确率。

预计35秒。依据：docs/FINAL_CONFERENCE_PAPER_20261201.md sections 1 and 5

## 第4页

文献按表示、评价和空间应用组织，不搬用文献成绩。15项参考都在论文，仍需本人打开核对并理解。

预计40秒。依据：configs/references_20261127.json; https://aclanthology.org/2024.findings-acl.137/; https://arxiv.org/abs/2104.08663; https://aclanthology.org/2024.emnlp-industry.104/

## 第5页

49、151、114分别用途不同，151不等于151个核实独立地点。混合来源37条不公开，不能复制旧评分扩充效果规模。

预计40秒。依据：data/clean/open_activity_v1_20261127/source_manifest.json; docs/FINAL_CONFERENCE_PAPER_20261201.md section 3

## 第6页

模型负责文本语义检索；规则负责有限的用途、条件和解释。研究排名与产品再排序分开，避免改旧实验。

预计45秒。依据：src/demo/server.py; src/retrieval/recommendation.py; src/demo/smart_server.py

## 第7页

30乘3乘5等于450，另22观察共472。题目由助手构造，不是真人独立测试；计时重复不增加独立意图数量。

预计40秒。依据：configs/public_functional_study_20261128.json; results/public_engineering_observations_20261128.jsonl

## 第8页

表格源自原450次计时。冷加载40.6秒与查询12毫秒不能混为同一延迟，10名称首位命中不是用户准确率100%。

预计45秒。依据：results/public_engineering_20261128.json

## 第9页

新图是事后来源诊断，全部10题均纳入，没有按成绩挑题。4、3、10是来源标签支持的题数，不可口述为独立真人准确率40%、30%、100%。

预计45秒。依据：configs/source_consistency_diagnostic_20261201.json; results/source_consistency_20261201.json

## 第10页

总分母每方法50。证据过滤后全是已支持是规则定义，不是效果创新证明。只过滤旧前五不补位，不能假称重测了完整产品。

预计45秒。依据：results/source_consistency_20261201.json

## 第11页

举例说明两类失败：词法缺少可区分命中；语义找到近邻但具体运动项目不对或未知。来源中的类别并非现时运营证明。

预计45秒。依据：results/source_consistency_20261201.json cases F11 and F13

## 第12页

真人任务均有实际记录，但不能把任务做完等同证据完整。零完整查询意味着不能编最终nDCG；60条可见AI建议且有聊天协助，不算独立盲评。

预计45秒。依据：results/post_review_sensitivity_v1_20261126.json; results/spotcheck_completed_20261128.json; results/sampled_agreement_summary.json

## 第13页

现场可演示绿地加野餐和运动约会。启动脚本不自动加载模型，初次BGE需等待约40至60余秒；失败不重复点或偷偷改方法。

预计35秒。依据：Start-App.ps1; src/retrieval/recommendation.py; docs/PRODUCT_INTEGRATION_20261129.md

## 第14页

说明代码作业已据本人反馈提交，main版本保留；新分析在独立分支。可复现不等于所有环境都已测试，A5000没有实测。

预计40秒。依据：docs/reproducibility_README.md; docs/storage_guard_repair_20261127.md; final-paper-20261201

## 第15页

结尾总结实际系统和有限观察，不承诺总体准确率、所有现实地点核验或原研究全部完成。本人仍需理解并练习这些解释。

预计30秒。依据：docs/FINAL_CONFERENCE_PAPER_20261201.md
