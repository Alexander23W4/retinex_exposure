
你给我完成run.md和report.md和README.md, run.md写清楚用户(要假设他刚刚clone了repo, 上面什么环境都没有)在win和ubuntu环境下分别
如何完成项目的构建, 运行那些命令, 每个命令都是干了什么干什么用的, 得到什么结果, 结果在哪里看. 

这样写:

windows:
...

ubuntu:
...


然后在report.md里面写我要写报告, 需要调试那些东西, 看那些性能结果, 输出的图片在哪里这些的, 就是告诉用户怎么基于我这个repo
自己做调试, 改一些参数(这些参数分别什么用, 怎么改, 什么原理都要写清楚), 能够使得效果更好, 
以及怎么通过性能指标评判效果好不好

readme.md的要求在readme.md





RR, 我需要那几个make 命令都有自己的Makefile里面的target, 比如TB_TARGET=...   让用户能够在Makefile里面配置, 然后target=$(TB_TARGET)这种, 不必每次在cml里面输入target=...
