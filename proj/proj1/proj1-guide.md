# CS61C Su20 Project 1 (Philspel) 复习 + 代码 Review + 下一步

> 写于 2026-12-02，对应 `E:\Cogito006\cs61c\proj\proj1` 当前状态。
> 原则：讲清楚概念、指出问题，**`processInput` 让你自己写**，这里只给思路和伪代码。

---

## 0. 这个项目到底要干什么（一句话）

读一本字典进哈希表 → 从 stdin 一个字符一个字符读 → 把输入**原样**输出到 stdout，只是遇到"字典里查不到的单词"时，在它后面加 ` [sic]`。

- **单词** = 连续的字母（`isalpha` 为真的字符）。数字、标点、空格都是分隔符，原样输出。
- 一个单词算"对"，只要下面 3 种形式**任一**在字典里：
  1. 原样 `NiCK`
  2. 首字母不动、其余全小写 `Nick`
  3. 全小写 `nick`

对照 sampleOutput 自己验证一下：`NiCK` 不加 sic（第 2 种变成 `Nick`，字典有）；`wEAVER` 加 sic（第 2 种是**首字母不动**、其余小写 → `weaver`，第 3 种也是 `weaver`，而字典里只有 `Weaver`）。⭐ 这个细节很多人做错。

---

## 1. 这个项目要用到的 C 知识（按出现顺序）

### 1.1 `void *`：C 的"泛型"

哈希表存的是 `void *key, void *data`——"指向某个东西，但我不管它是什么类型"。
- 任何指针都能隐式转成 `void *`，反过来也行（C 里不需要强转，写了更清楚）。
- `void *` **不能解引用、不能做指针算术**（编译器不知道它指向多大的东西）。所以 `stringHash` 一进来就 `char *string = (char *)s;`。

### 1.2 函数指针

```c
unsigned int (*hashFunction)(void *);
```
读法：`hashFunction` 是一个**指针**，指向"参数是 `void *`、返回 `unsigned int` 的函数"。
- `createHashTable(2255, &stringHash, &stringEquals)` 把你写的两个函数"交给"哈希表。
- 调用：`table->hashFunction(key)`（和 `(*table->hashFunction)(key)` 等价）。
- 为什么这么设计：哈希表不需要知道存的是字符串，换成存整数只要换两个函数。和 Python 的 `sorted(key=...)` 一个思路。

### 1.3 `struct`、`->`、`typedef`、`**`

```c
struct HashBucket { void *key; void *data; struct HashBucket *next; };
typedef struct HashTable { int size; struct HashBucket **data; ... } HashTable;
```
内存图：
```
table ──► HashTable { size=2255, data ──► [ ptr0 | ptr1 | ... | ptr2254 ] }
                                              │
                                              ▼
                                   HashBucket{key,data,next} ──► HashBucket{...} ──► NULL
```
- `data` 是 `struct HashBucket **`：一个**数组**，每个元素是**指向链表头的指针**。
- `p->x` 就是 `(*p).x`。

### 1.4 C 字符串

- 字符串 = 以 `'\0'` 结尾的 `char` 数组。`strlen` **不算** `'\0'`。
- 所以复制一个字符串要 `malloc(strlen(s) + 1)`。（你写对了 ✅）
- `strcpy(dst, src)` 复制；`strcmp(a, b) == 0` 表示相等。

### 1.5 ⭐ 为什么每个字典单词都要单独 `malloc`？

自问自答练习：如果直接 `insertData(dictionary, buffer, buffer)`，会发生什么？

> 答：哈希表只存**指针**，不存内容。所有节点都指向同一个 `buffer`，读完字典后它们全都等于最后一个单词；而且 `buffer` 是栈上的局部变量，函数返回后就失效（悬空指针）。所以要在**堆上**给每个单词一份独立的拷贝，生命周期一直到程序结束。（L4 讲的栈 vs 堆，这就是实战。）

### 1.6 文件 I/O

| 函数 | 作用 | 要点 |
|---|---|---|
| `FILE *f = fopen(name, "r")` | 打开文件 | 失败返回 `NULL`，必须检查 |
| `fscanf(f, "%60s", buf)` | 读一个"非空白串" | 返回成功读到的项数；读到文件尾返回 `EOF` |
| `int c = fgetc(f)` / `getchar()` | 读一个字符 | **返回 `int` 不是 `char`** |
| `putchar(c)` / `printf` | 写 stdout | 正式输出只能走 stdout |
| `fprintf(stderr, ...)` | 写调试信息 | 不参与评分 |
| `fclose(f)` | 关闭 | |

⭐ 为什么 `getchar` 返回 `int`？因为它要能表示 256 种字节**加上**一个额外的 `EOF`（通常是 -1）。如果你用 `char c` 接，字节 `0xFF` 和 `EOF` 就分不清了。**一定写 `int c;`**。

### 1.7 `<ctype.h>`

- `isalpha(c)`：是不是字母。
- `tolower(c)`：转小写（不是字母就原样返回）。
- 参数要是 `unsigned char` 范围或 `EOF`；对 `char` 变量先 `(unsigned char)` 再传，否则非 ASCII 字节是负数 → 未定义行为。你在 hash 里已经有这个意识了 ✅。

### 1.8 动态增长的缓冲区（最后 20% 分）

单词长度不设上限时，不能用 `char buf[61]`。标准做法：
```
cap = 16; len = 0; buf = malloc(cap)
每来一个字符：
    if len + 1 >= cap:          // 留一个位置给 '\0'
        cap *= 2
        tmp = realloc(buf, cap) // realloc 可能搬家，必须用返回值
        if tmp == NULL: 报错退出
        buf = tmp
    buf[len++] = c
结束时 buf[len] = '\0'
```
为什么"翻倍"而不是"+1"：翻倍让总拷贝量是 O(n)，+1 是 O(n²)。（和 Python list、C++ vector 一样的摊还分析。）

---

## 2. 代码 Review

### 🔴 Bug：`philspel.c:116` 把文件名当文件句柄传了

```c
while(fscanf(dictName, "%60s", buffer) == 1){   // ❌ dictName 是 char*
```
应该传 `file`（`FILE *`）。gcc 11 只给 warning（`incompatible pointer type`），所以能编过，但运行时 `fscanf` 会把字符串的字节当成 `FILE` 结构体去读 → 段错误或乱七八糟。新版 gcc 14 已经直接把这个当 error。

教训：**C 的 warning 基本都是 bug**。建议在 Makefile 的 `CFLAGS` 里临时加 `-Wextra -Werror`，逼自己清零 warning（交作业前可以去掉 `-Werror`）。

### 🟢 `stringHash`：正确
- 这是经典的 `h = h*31 + c`（Java `String.hashCode` 同款）。
- `unsigned int` 溢出是**有定义的**（取模 2³²），所以放心乘。如果是 `int`，溢出是未定义行为，而且可能变负数。
- `(unsigned char)*string` 很好。

### 🟢 `stringEquals`：正确
`strcmp(...) == 0` 恰好返回 1/0，满足"相等返回非零"。

### 🟡 `insertData`：正确，但可以更简单
- 你走到链表尾部再挂上去，正确，但每次插入是 O(链长)。
- 题目不要求顺序，**头插**只要两行，O(1)：先让新节点的 `next` 指向当前头，再让桶指向新节点。自己写一下，画个图确认顺序不能反。
- 小点：`int index = hash % table->size;`——这里 `table->size` 是 `int`，和 `unsigned` 运算时会被转成 `unsigned`，结果非负，没问题。思考题：如果 `hashFunction` 返回 `int` 且是负数，`index` 会怎样？（答：C 里负数 `%` 结果为负 → 数组越界。）

### 🟢 `findData`：正确
遍历链表、用 `equalFunction` 比较、找不到返回 `NULL`。完美。

### 🟡 `readDictionary`：修完 bug 后对前 80% 是对的
- `char buffer[61]` + `"%60s"`：宽度 60，再留一个给 `'\0'`，✅ 一点都不差。
- `malloc` 失败检查 ✅。
- 局限：超过 60 个字符的单词会被**悄悄切成两段**插进去。最后 20% 分需要改成 `fgetc` + 动态缓冲（见 1.8）。

### ⚪ `processInput`：还没写

---

## 3. 下一步（按顺序做）

### Step 1：修 bug，跑通编译
WSL 里：
```bash
cd /mnt/e/Cogito006/cs61c/proj/proj1
make clean && make        # 应该 0 warning
```
此时 `make test` 会全 diff 出来（因为 processInput 是空的），正常。

### Step 2：设计 `processInput`（先在纸上画状态机）

只有两种状态："在单词里" / "不在单词里"。

```
word = 空
循环：
    c = getchar()
    if c 是字母:
        把 c 追加到 word
    else:
        if word 非空:
            输出 word；如果 word 拼错，再输出 " [sic]"
            清空 word
        if c == EOF: 结束循环
        putchar(c)          // 非字母字符原样输出
```
⭐ 注意 sampleInput 最后一行**没有换行符**：`linefeed` 后面直接 EOF。你的循环必须在 EOF 时也把最后一个单词"冲"出去（上面的伪代码已经处理了，确认你理解为什么 EOF 判断放在 flush 之后）。

### Step 3：写一个辅助函数判断拼写
建议签名：`int isCorrect(char *word)`（记得在 philspel.c 顶部声明，或者写在 processInput 前面）。
- 第 1 种：直接 `findData(dictionary, word)`。
- 第 2/3 种：**不要改 `word` 本身**（你还要原样打印它），先 `malloc(strlen(word)+1)` 拷一份再改，用完 `free`。
- 第 2 种：下标从 1 开始 `tolower`；第 3 种：从 0 开始。

### Step 4：`make test`，然后自己造边界测试
```bash
make test
printf ''            | ./philspel sampleDictionary   # 空输入
printf 'word'        | ./philspel sampleDictionary   # 无换行结尾
printf '123 !!! '    | ./philspel sampleDictionary   # 没有字母
python3 -c "print('a'*1000)" | ./philspel sampleDictionary   # 超长单词
valgrind --leak-check=full ./philspel sampleDictionary < sampleInput
```
字典里的单词不 free 没关系（程序结束操作系统会回收），但 `isCorrect` 里的临时拷贝**必须 free**，valgrind 能帮你抓。

### Step 5：最后 20%——去掉 60 字符上限
把 1.8 的动态缓冲用在两处：`processInput` 的 `word`，以及把 `readDictionary` 从 `fscanf` 改成 `fgetc` 逐字符读（以空白分隔）。可以把"往缓冲里追加一个字符"抽成一个小函数，两处共用。

---

## 4. 自测题（写 processInput 前先答）

1. `char c = getchar();` 为什么是 bug？
2. 输入 `this!is$wrng$words`，程序会依次检查哪几个单词？
3. `wEAVER` 第 2 种形式是什么？为什么它被标 `[sic]`，而 `NiCK` 不会？
4. 如果你在 `isCorrect` 里直接对 `word` 做 `tolower`，输出会错在哪里？
5. `realloc` 之后为什么不能继续用旧指针？

---

## 5. 写代码过程中新遇到的 C 知识（2026-12-02 补充）

### 5.1 文件名 vs 文件句柄（`FILE *`）
```c
FILE *file = fopen(dictName, "r");   // 文件名只在这里用一次
fscanf(file, "%60s", buf);           // 之后读写、关闭都用句柄
fclose(file);
```
- `dictName` 只是一串字符 `"sampleDictionary"`；`file` 是 `fopen` 返回的"书签"，里面记着读到哪、缓冲区在哪。
- 把 `char *` 传给要 `FILE *` 的函数：gcc 11 只给 warning，运行时会把字符串字节当 `FILE` 结构体解析 → 段错误。
- ⭐ 口诀：**名字只给 fopen，其余全用 FILE \***。

### 5.2 三个"白送"的流：stdin / stdout / stderr
| 流 | 默认 | 本项目用途 |
|---|---|---|
| `stdin` | 键盘 | `processInput` 的输入，用 `getchar()` 读，**不需要 fopen/fclose** |
| `stdout` | 屏幕 | 正式输出（`putchar` / `fputs(s, stdout)` / `printf`），被评分 |
| `stderr` | 屏幕 | 调试信息 `fprintf(stderr, ...)`，不进评分 |

Shell 的重定向决定它们实际连到哪：
```bash
cat sampleInput | ./philspel sampleDictionary > testOutput
#   └─ 管道：灌进 stdin              └─ stdout 写进文件
./philspel sampleDictionary < sampleInput   # 效果相同：< 把文件接到 stdin
```
程序根本不知道 `sampleInput` 这个文件名。这就是 Unix "一切皆流" 的好处：同一个程序可以读键盘、读文件、读另一个程序的输出。

### 5.3 输出函数小对比
| 函数 | 作用 | 会不会自动加换行 |
|---|---|---|
| `putchar(c)` | 写一个字符到 stdout | 否 |
| `fputs(s, stdout)` | 写一个字符串 | **否** |
| `puts(s)` | 写一个字符串 | **会加 `\n`** ← 本项目不能用，会多出换行 |
| `printf("%s", s)` | 格式化输出 | 否 |

### 5.4 ⭐ 函数声明（原型）和 implicit declaration
C 编译器**从上往下只扫一遍**。在第 163 行调用 `flushWord` 时，它还没见过第 178 行的定义，于是：
1. C89 的老规矩：**猜**它是 `int flushWord()`（参数随便、返回 int）→ warning: implicit declaration
2. 到第 178 行发现其实是 `void flushWord(char *)` → warning: conflicting types

这次碰巧能跑，因为调用约定恰好兼容；如果参数是 `double`、返回值是指针，猜错就会传错值或截断指针。C99 起这已经是错误，gcc 14 直接报 error。

两种修法：
```c
// 方法 A：顶部写原型（推荐，也是 .h 文件存在的意义）
void flushWord(char *word);

// 方法 B：把定义挪到调用者上面
```
`philspel.h` 里那些 `extern ...` 就是原型：`main` 写在最上面却能调用 `readDictionary`，就是因为 `#include "philspel.h"` 提前声明了。

### 5.5 ⭐ Buffer overflow 与"未定义行为"(UB)
```c
char word[61];
word[length++] = c;   // length 到 61、62……就写到数组外面
```
- C **不做数组边界检查**。越界写会踩坏栈上相邻的东西（别的局部变量、保存的返回地址）。
- 实测：
  - 200 个 `a` → `Aborted`，退出码 134（= 128 + 6，6 是 SIGABRT）。gcc 在栈上放了个"金丝雀"(stack canary)，函数返回前发现它被改了，主动 abort，防止被利用。
  - 61 个 `a` → 看起来输出完全正常，**但已经越界了**。
- ⭐ **UB 的可怕之处：不崩溃 ≠ 没 bug**。它可能今天正常、换个编译选项就崩、或者被攻击者利用（历史上大量安全漏洞就是这种）。

### 5.6 工具：AddressSanitizer (ASan)
```bash
gcc -g -std=c99 -fsanitize=address -o asan philspel.c hashtable.c
python3 -c "print('a'*200)" | ./asan sampleDictionary
# ==ERROR: AddressSanitizer: stack-buffer-overflow ... WRITE of size 1
#     #0 in processInput philspel.c:158      ← 直接告诉你哪一行
```
| | ASan | valgrind |
|---|---|---|
| 原理 | 编译时插桩 | 运行时模拟 CPU |
| 速度 | 约慢 2 倍 | 约慢 20–50 倍 |
| 栈数组越界 | ✅ 能抓 | ❌ 基本抓不到 |
| 内存泄漏 | ✅（LeakSanitizer） | ✅ |
| 需要重新编译 | 是 | 否 |

开发时建议两个都会用：ASan 抓越界，valgrind 查泄漏。（WSL 里没装的话 `sudo apt install valgrind`。）

### 5.7 `<ctype.h>` 的参数陷阱（回顾 1.7）
`tolower(wordCopy[i])` 里 `wordCopy[i]` 是 `char`，在 x86 上是**有符号**的。遇到非 ASCII 字节（比如 UTF-8 中文的某个字节 `0xE4`）就是负数 → 传给 `tolower` 是未定义行为。统一写 `tolower((unsigned char)x)`。

### 5.8 自测题（第二批）
1. 为什么 `processInput` 不需要 `fopen`，而 `readDictionary` 需要？
2. 把 `fputs(word, stdout)` 换成 `puts(word)`，sampleOutput 的 diff 会出现什么？
3. 去掉 `void flushWord(char *word);` 这行原型，编译器会怎么"猜"这个函数的类型？
4. 输入 61 个 `a` 时程序没崩，为什么仍然说它有 bug？
5. 退出码 134 是怎么算出来的？

---

## 6. 动态缓冲区阶段遇到的 C 知识（2026-12-02 补充）

### 6.1 ⭐ 局部变量不会自动初始化
```c
char *word;          // 里面是栈上之前遗留的随机值（"垃圾值"）
word[0] = 'a';       // 往随机地址写 → SEGV
free(word);          // free 一个随机地址 → 崩溃
```
- 只有**全局变量 / static 变量**会自动初始化成 0（比如 `HashTable *dictionary;` 一开始是 NULL）。
- 局部变量（在栈上）声明后的值是**未定义的**。指针尤其危险：它看起来像个地址，但指向哪里没人知道。
- 习惯：指针声明时就给值，`char *p = NULL;` 或 `char *p = malloc(n);`。
- `-Wall` 在默认 `-O0` 下抓不到这个；加 `-O2` 会触发 `may be used uninitialized` 警告；ASan 运行时一定能抓到。

### 6.2 `realloc` 的完整规则
```c
void *realloc(void *ptr, size_t newSize);
```
| 情况 | 行为 |
|---|---|
| `ptr` 是 malloc/realloc 得来的 | 扩容（可能原地，可能搬家）；内容保留 |
| `ptr == NULL` | 等价于 `malloc(newSize)` |
| `ptr` 是随机值 / 栈地址 / 已经 free 过 | **未定义行为** |
| 失败 | 返回 NULL，**旧内存原封不动、仍然有效** |

正确写法：
```c
char *tmp = realloc(buf, newCap);
if (tmp == NULL) {        // 失败：buf 还活着
  free(buf);
  exit(1);
}
buf = tmp;                // 成功才覆盖
```
❌ `buf = realloc(buf, newCap);` 失败时把 buf 覆盖成 NULL → 旧内存再也找不回来（泄漏）+ 下一步写 NULL 崩溃。

### 6.3 动态缓冲区的不变量（invariant）
任何时刻都要成立：
1. `data` 指向一块**真实存在的**、大小为 `cap` 的堆内存
2. `len < cap`（永远留一格给 `'\0'`）
3. `data[0..len-1]` 是已读的字符

写代码时每改一行就问一句"这三条还成立吗？"——第 6.1 的 bug 就是第 1 条在一开始就不成立。

### 6.4 翻倍扩容为什么是 O(n)
容量 16→32→64→…→n，总拷贝量 16+32+…+n < 2n。每次只 +1 则是 1+2+…+n ≈ n²/2。

### 6.5 自测题（第三批）
1. 全局变量 `HashTable *dictionary;` 和局部变量 `char *word;` 刚声明时的值分别是什么？
2. `realloc` 失败后，原来的指针还能用吗？
3. 为什么 `buf = realloc(buf, n);` 是不好的写法？
4. 如果 `char *word = NULL; size_t cap = 0;`，扩容公式 `cap * 2` 会出什么问题？怎么改？
5. 为什么 `processInput` 里的缓冲区可以复用（只把 len 归零），而字典单词必须各自 malloc 一份？

---

## 7. Terminal 管道七关（用 philspel 练 stdin / stdout / 重定向）

> 全部在 **WSL Ubuntu** 里、proj1 目录下运行。先 `make` 生成 `./philspel`。
> ⚠️ 提示符里有 `MINGW64` 说明你在 Git Bash，那里没有 make/gcc，先输入 `wsl` 切过去。

| | Git Bash | WSL Ubuntu |
|---|---|---|
| 提示符 | `...MINGW64 /e/...` | `cogito06@...:/mnt/e/...$` |
| E 盘路径 | `/e/Cogito006/...` | `/mnt/e/Cogito006/...` |
| gcc / make / valgrind | ❌ | ✅ |

**核心三个符号**：`<` 文件 → stdin；`>` stdout → 文件（覆盖，`>>` 追加）；`|` 左边 stdout → 右边 stdin。程序只管读 stdin、写 stdout，由 shell 负责接线。

### 第 1 关：手动交互
```bash
./philspel sampleDictionary
```
打字回车看输出，`Ctrl+D` 发送 EOF 结束（不是 Ctrl+C）。stdin 默认就是键盘。

### 第 2 关：三种喂输入的方式，效果一样
```bash
./philspel sampleDictionary < sampleInput
cat sampleInput | ./philspel sampleDictionary
echo "Nick nICK weaver" | ./philspel sampleDictionary
```

### 第 3 关：分开 stdout 和 stderr
```bash
./philspel sampleDictionary < sampleInput > out.txt      # 屏幕上只剩 stderr
./philspel sampleDictionary < sampleInput 2> /dev/null   # 丢掉 stderr
```
文件描述符编号：stdin=0，stdout=1，stderr=2。`/dev/null` 是"黑洞"文件。

### 第 4 关：自己复刻 make test
```bash
./philspel sampleDictionary < sampleInput > out.txt 2>/dev/null
diff sampleOutput out.txt && echo PASS
```
diff 无输出、返回 0 = 完全一致；`&&` = 前面成功才执行后面。故意改 out.txt 一个字再 diff，看它怎么报差异。

### 第 5 关：管道串起来做统计
```bash
# 一共几个 [sic]
./philspel sampleDictionary < sampleInput 2>/dev/null | grep -o "\[sic\]" | wc -l
# 拼错的是哪些词
./philspel sampleDictionary < sampleInput 2>/dev/null | grep -oE "[A-Za-z]+ \[sic\]"
```

### 第 6 关：拿真字典玩
```bash
sudo apt install wamerican
./philspel /usr/share/dict/words < README.md 2>/dev/null
```
技术词会被大量标 `[sic]` —— 这就是真拼写检查器需要"自定义词典"的原因。

### 第 7 关：用 Python 生成测试数据（评分器就是这么做的）
```bash
python3 -c "print('a'*100000)" | ./philspel sampleDictionary 2>/dev/null | wc -c
```
先猜结果（提示：100000 + 6 + 1，6 和 1 分别是什么？），再跑验证。

### 为什么值得学
Proj2 以后用 Venus 跑测试、训练时 `tail -f train.log | grep loss` 看日志、`nohup python train.py > log 2>&1 &` 后台跑实验，用的都是这一套。

### 自测题（第四批）
1. `cmd > out.txt 2>&1` 和 `cmd 2>&1 > out.txt` 有什么区别？
2. 为什么第 1 关要按 Ctrl+D 而不是 Ctrl+C？两者分别发生了什么？
3. `cat sampleInput | ./philspel ...` 和 `./philspel ... < sampleInput`，哪个多启动了一个进程？
4. 第 7 关的答案为什么是 100007？
5. 为什么运行当前目录的程序必须写 `./philspel`？

### 七关里用到的命令速查
| 命令 / 符号 | 意思 | 用途 / 例子 |
|---|---|---|
| `cat 文件` | con**cat**enate，把文件内容输出到 stdout | 看文件内容；`cat a b > c` 把两个文件拼起来 |
| `echo "文字"` | 把参数原样输出到 stdout（末尾加换行） | 临时造一行输入：`echo "hi" \| ./philspel d` |
| `\|` | 管道：左边程序的 stdout 接到右边程序的 stdin | 把小工具串成流水线 |
| `<` | 把文件接到程序的 stdin | `./philspel d < sampleInput` |
| `>` / `>>` | 把 stdout 写进文件（覆盖 / 追加） | 保存输出、写日志 |
| `2>` | 只重定向 stderr（文件描述符 2） | `2>/dev/null` 丢掉调试信息 |
| `2>&1` | 把 stderr 并到 stdout 当前指向的地方 | `cmd > log 2>&1` 两者都进 log |
| `/dev/null` | 黑洞文件：写进去就消失，读出来是空 | 丢弃不想看的输出 |
| `diff a b` | 逐行比较两个文件，相同则无输出、返回 0 | 测试：期望输出 vs 实际输出 |
| `&&` | 前一条命令成功（返回 0）才执行后一条 | `make && ./philspel d` |
| `grep 模式` | 只保留匹配的行；`-o` 只输出匹配部分；`-E` 扩展正则 | 在输出里找东西：`grep loss train.log` |
| `wc` | word count；`-l` 行数，`-c` 字节数，`-w` 词数 | 计数：`... \| wc -l` |
| `python3 -c "代码"` | 直接执行一行 Python | 快速生成测试数据 |
| `make` | 读取 Makefile，按依赖关系编译 | 改完代码重新编译 |
| `./程序` | 运行**当前目录**下的程序（Linux 不会自动搜当前目录） | `./philspel` |
| `Ctrl+D` | 给 stdin 发 EOF（"输入结束了"） | 结束手动输入 |
| `Ctrl+C` | 给程序发 SIGINT 信号，强制中断 | 程序卡住时 |
| `pwd` | print working directory，显示当前所在目录 | 确认自己在哪 |

**Unix 哲学**：每个程序只做一件事（cat 只输出、grep 只过滤、wc 只计数），通过管道组合出复杂功能。philspel 也是这样一个"过滤器"：stdin 进，stdout 出。
