# 《机器人学习的终结与最后的研究议程》中文导读

## 原文来源

Kyle Vedder，《The End of Robot Learning and The Last Research Agenda》，发表于作者个人网站 vedder.io。[阅读英文原文](https://vedder.io/misc/end_of_robot_learning.html)

## 摘要节译

> 最后的研究议程，是通过“真实世界 → 传统仿真 → 真实世界”这条路线，把强化学习引入训练流程。

译自[原文开头的 TL;DR](https://vedder.io/misc/end_of_robot_learning.html#the-end-of-robot-learning-and-the-last-research-agenda)。

## 文章主旨

Vedder 认为，机器人学习可能沿着大语言模型的训练路线发展：先用大规模示范数据做模仿学习（IL），再用强化学习（RL）提高任务成功率。困难在于，机器人既缺少像网页语料那样容易扩充的预训练数据，也缺少能低成本重复试验的后训练环境。

原文章节 [Robot Learning Today](https://vedder.io/misc/end_of_robot_learning.html#robot-learning-today) 和 [The Last Research Agenda](https://vedder.io/misc/end_of_robot_learning.html#the-last-research-agenda)。

以一道答案可验证的数学题为例，同一道题可以让语言模型独立作答多次，再按结果给整条生成轨迹打分。机器人也可以尝试同一任务多次，但真机难以恢复到相同的初始状态。若一个长任务只在结束时给出成败信号，就更难判断哪些动作对结果起了作用。这就是文中所说的信用分配问题。

原文章节 [Background: What makes RL hard, and how do LLMs sidestep it?](https://vedder.io/misc/end_of_robot_learning.html#background-what-makes-rl-hard-and-how-do-llms-sidestep-it) 和 [The options for RL for Robots](https://vedder.io/misc/end_of_robot_learning.html#the-options-for-rl-for-robots)。

## 三条机器人强化学习路线

| 路线 | 文章指出的主要难点 |
| --- | --- |
| 真机训练 | 反复采样和重置成本高。短任务已有成功案例，长任务的信用分配更难。 |
| 学习式仿真 | 动作条件视频模型可以生成逼真的画面，却可能学错动作的物理后果，例如手还没碰到袋子，提手就已经向手移动。 |
| 传统物理仿真 | 可以重复试验并显式模拟物理过程，但接触、物体形变、视觉保真度和场景搭建都会影响策略向真机迁移。 |

表格依据 [The options for RL for Robots](https://vedder.io/misc/end_of_robot_learning.html#the-options-for-rl-for-robots)。

作者押注第三条路线。他预期，编程智能体能降低改进仿真器和搭建场景的人工成本，而经过仿真与真实数据共同预训练的基础策略，可能更能适应从仿真到真机的差异。这是作者的研究判断。

原文章节 [The Bull Case for Traditional Sim](https://vedder.io/misc/end_of_robot_learning.html#the-bull-case-for-traditional-sim)。
