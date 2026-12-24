---
title: "Linux 上学 C++（一）：环境与第一个程序"
date: 2026-12-25T05:20:00+08:00
draft: false
tags: ["Linux", "C++"]
categories: ["学习笔记"]
summary: "从安装编译工具链开始，在 Linux 上写、编译、调试第一个 C++ 程序，并用 Makefile 把编译过程管起来。"
---

## 为什么在 Linux 上写 C++

Linux 是 C/C++ 的原生环境：编译器、调试器、构建工具都是第一公民，服务器和嵌入式场景也基本都是 Linux。常用工具就三样：

| 工具 | 作用 |
|---|---|
| `g++` | 编译器，负责把源码变成可执行文件 |
| `gdb` | 调试器，可以单步执行、看变量和调用栈 |
| `make` | 构建工具，按规则自动决定哪些文件需要重新编译 |

## 安装工具链

Ubuntu / Debian 下一条命令就够：

```bash
sudo apt update
sudo apt install -y build-essential gdb cmake
```

检查版本：

```bash
g++ --version
gdb --version
```

## 第一个程序

新建 `hello.cpp`：

```cpp
#include <iostream>
#include <string>
#include <vector>

int main() {
    std::vector<std::string> langs{"C++", "Linux"};
    for (const auto& lang : langs) {
        std::cout << "Hello, " << lang << "!\n";
    }
    return 0;
}
```

编译并运行：

```bash
g++ -std=c++20 -Wall -Wextra -O2 hello.cpp -o hello
./hello
```

这几个编译选项值得从第一天就养成习惯：

- `-std=c++20`：指定标准，避免编译器默认标准太旧。
- `-Wall -Wextra`：打开常用警告，很多 bug 编译器其实早就发现了。
- `-O2`：开启优化，平时运行更快。
- `-o hello`：指定输出文件名；不写的话默认叫 `a.out`。

## 用 Makefile 管理编译

每次手敲一长串编译命令太麻烦。写一个 `Makefile`：

```makefile
CXX      := g++
CXXFLAGS := -std=c++20 -Wall -Wextra -O2 -g

hello: hello.cpp
	$(CXX) $(CXXFLAGS) $< -o $@

.PHONY: clean
clean:
	rm -f hello
```

注意命令行前面必须是 **Tab** 而不是空格，这是新手最常见的问题之一。之后只需要：

```bash
make        # 编译
make clean  # 清理
```

## 用 gdb 看一眼程序内部

编译时加上 `-g` 保留调试信息，然后：

```bash
gdb ./hello
```

进入后常用命令：

```text
break main     # 在 main 函数处下断点
run            # 运行到断点
next           # 单步执行（不进入函数）
step           # 单步执行（进入函数）
print langs    # 查看变量
continue       # 继续运行
quit           # 退出
```

## 下一步

- 多文件编译：头文件、源文件与链接的基本规则
- 用 CMake 管理稍大一点的项目
- 学一点 Linux 进程与信号，理解程序是怎么被运行起来的
