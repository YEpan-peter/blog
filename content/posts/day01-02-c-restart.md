---
title: "Day 1–2：从 gcc 的四个步骤，到 2147483647 + 1"
date: 2026-12-29T22:30:00+08:00
draft: false
tags: ["C", "学习日记", "gcc"]
categories: ["日志"]
summary: "计划头两天：编译链路和变量类型。写了 hello.c 的四步编译、多文件编译和三个小程序，也踩了几个真坑——比如 0.1+0.2 用默认 %f 根本看不出误差。"
---

计划从 12 月 28 日开始，头两天都在 W1「C 语言重启」里。计划表上的六个勾都打了，但干得怎么样得分开说，记账一样记下来。

## 两天的账

| 日期 | 主题 | 计划 | 实际 |
|---|---|---|---|
| 12-28 周一 | Day 1 · 把编译链路摸清楚 | 读 60′ / 敲 120′ / 复盘 60′ | 三件都做了，`~/cpp/c-learn/d01/` 里有代码也有 `notes.md`，16:52 打卡 |
| 12-29 周二 | Day 2 · 变量、类型与 printf | 读 60′ / 敲 110′ / 复盘 70′ | 计划里 5 个小程序先写了 3 个；复盘只打了勾，表还没落到 `notes.md`，就先写在下面 |

总进度 6/189（3%），第一周 6/21（28%）。计划表在 [panye.blog/plan](https://panye.blog/plan/)，每天点复选框就行，不用手改文章。

## Day 1 · 编译四步

今天第一件事不是写代码，是把一条 `gcc` 命令拆成四步看个明白：

```bash
gcc -E helloworld.c -o helloworld.i   # 预处理：展开 #include、宏，得到纯 C
gcc -S helloworld.c -o helloworld.s   # 编译：生成汇编
gcc -c helloworld.c -o helloworld.o   # 汇编：生成目标文件（机器码，还没链接）
gcc helloworld.o -o hello             # 链接：目标文件和库合成可执行文件
```

几步产物的大小差别挺直观：`helloworld.i` 有 21 KB（几十行代码，被 `<stdio.h>` 的声明撑起来的），`helloworld.s` 只有 664 字节，`helloworld.o` 1.5 KB。打开 `.s` 看，开头是给 `main` 准备栈帧的几行（`pushq %rbp`、`movq %rsp, %rbp`），然后是传参、调用——而且 `printf("Hello world\n")` 被编译器换成了 `call puts@PLT`，因为只是打一行带换行的字符串。两行 C 能对上几十条汇编，算是第一次直观看到「预处理→编译→汇编→链接」各自到底产出了什么。

一步到位的写法，警告开满：

```bash
gcc -Wall -Wextra helloworld.c -o hello
```

然后练多文件：`add.h` 只放声明，`add.c` 放定义，`main.c` 只 `#include "add.h"`，编译时两个 `.c` 一起交给 gcc：

```bash
gcc -Wall -Wextra main.c add.c -o add
```

### 当天真踩的两个坑

```text
$ mkdir ./c-learn/d1
mkdir: No such file or directory
```

父目录 `c-learn` 不存在，`mkdir` 不会自动建上层，要么 `-p`，要么先建父目录。我一开始把练习目录建在了 `~/c-learn/d1`，后来发现计划里写的是 `~/cpp/c-learn/d01`，里面只有两个文件，干脆删了重来，统一到 `~/cpp/c-learn/` 下面。

```text
$ hello
-bash: hello: command not found
```

当前目录不在 `PATH` 里，自己编出来的程序要写 `./hello` 才会执行。

## Day 2 · 变量、类型与 printf

计划里列了 5 个小程序：打印各类型 `sizeof`、验证 int 溢出、0.1+0.2 精度实验、scanf/printf 各种格式串、字符与 ASCII 互转。晚上写完前三个，后两个明后天补上。

### ① sizeof：结果不能背，要看平台

`sz.c` 在这台 VPS（Ubuntu，x86-64）上打出来的：

```text
sizeof(int):4
sizeof(char):1
sizeof(size_t):8
sizeof(short):2
sizeof(long):8
sizeof(long long):8
```

顺手把没打印的补全，整理成表：

| 类型 | 大小（x86-64 Linux） | 范围 | printf |
|---|---|---|---|
| `char` | 1 | −128 ~ 127 | `%c` / `%hhd` |
| `unsigned char` | 1 | 0 ~ 255 | `%hhu` |
| `short` | 2 | −32768 ~ 32767 | `%hd` |
| `unsigned short` | 2 | 0 ~ 65535 | `%hu` |
| `int` | 4 | −2147483648 ~ 2147483647 | `%d` |
| `unsigned int` | 4 | 0 ~ 4294967295 | `%u` |
| `long` | 8 | ±9.22×10¹⁸ | `%ld` |
| `long long` | 8 | ±9.22×10¹⁸ | `%lld` |
| `size_t` | 8 | 0 ~ 2⁶⁴−1 | `%zu` |
| `float` | 4 | ±3.4×10³⁸，6~7 位有效数字 | `%f` |
| `double` | 8 | ±1.8×10³⁰⁸，15~17 位有效数字 | `%f` |
| 指针 `void *` | 8 | — | `%p` |

两个要记住的点：

- `long` 在这台机器上是 8 字节，同一段代码拿到 Windows（LLP64）上 `long` 就是 4 字节。所以 `sizeof` 的结论不能死背，程序里也别假设，打印用 `%zu`。
- 我 `sz.c` 里用的是 `%zd`，`sizeof` 返回的是 `size_t`（无符号），规范写法是 `%zu`。`gcc -Wall -Wextra` 没报错，但这是个该改的毛病。

### ② int 溢出：2147483647 + 1

```c
int a = 2147483647;
int b = a + 1;
printf("(int)b = %d + 1 = %d\n", a, b);
```

```text
(int)b = 2147483647 + 1 = -2147483648
```

`INT_MAX` 加一绕回到了 `INT_MIN`，补码表示下并不奇怪。但严格来说这是**未定义行为**：有符号溢出在标准里没有定义，编译器优化时可以假设它不会发生。我实测 `-O0` 和 `-O2` 都打出 `-2147483648`，但这是「碰巧」，不能依赖。要确定的回绕就换成 `unsigned`（标准明确规定按 2ᴺ 取模），或者加 `-fwrapv`。

（输出里「2147483647 + 1 = -2147483648」里的第一个数其实是变量 `a` 的值，不是算式重新算的——格式串写成 `%d + 1 = %d` 偷了点懒，效果倒是刚好。）

### ③ 0.1 + 0.2：误差被 %f 藏起来了

```c
float a = 0.1, b = 0.2;
printf("%f + %f = %f\n", a, b, a + b);
```

```text
0.100000 + 0.200000 = 0.300000
```

看着像 `0.1 + 0.2 == 0.3` 成立。并不成立，只是 `%f` 默认只打 6 位小数，误差被截没了。换 `%.10f`、再拿 `double` 对照（另写的验证，不算今天的任务）：

```text
float  0.3000000119
double 0.30000000000000004
sizeof float=4 double=8 long double=16 void*=8
```

`float` 存 0.1 本身就有误差，加完是 0.3000000119；`double` 精确到 0.30000000000000004。所以浮点数不要用 `==` 比，老老实实 `fabs(x - y) < 1e-6`（精度按场景定）。比结论更值钱的教训是：**打印位数不够，实验就白做了**——原程序给出的「没问题」是假的。

## 明天

- 补 Day 2 剩下的两个程序：`scanf`/`printf` 的格式串（宽度、精度、`%*d`）和字符与 ASCII 互转；
- 把上面那张表抄进 `~/cpp/c-learn/d02/notes.md`；
- Day 3 是运算符与位运算：优先级与结合性、自增自减、`& | ^ ~ << >>`、补码，5 道位运算题，再手算 `-1` 的补码和 `0xFFFFFFFF`。

两天下来最直接的感受：以前「学过」的东西，一动手就露缝。像 `char *s = "hello"` 能不能改、野指针和悬垂指针的区别，诊断卷上还欠着的题（记在那篇[九周计划](/posts/nine-week-plan/)里），都得靠这样一道道写出来补。先把这两天的代码和坑老老实实记完，一天一天来。

慢没关系，别停就行。
