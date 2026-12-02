# CS61C Su20 第 4 讲：C 的内存管理

来源：`E:\Cogito006\cs61c\slides\lec04.pdf`（50 页正课 + 6 页附加）

这是最后一讲 C，之后进入 RISC-V 汇编。

---

## 1. C 程序的内存布局 ⭐（第 5–12 页）

```
高地址 ~FFFF FFFF  ┌──────────────┐
                   │    stack     │  局部变量，向下增长 ↓
                   │      ↓       │
                   │   （空白）    │  ← 操作系统禁止访问（通过虚拟内存）
                   │      ↑       │
                   │    heap      │  malloc 分配，向上增长 ↑
                   ├──────────────┤
                   │ static data  │  全局变量、static 变量、字符串字面量
                   ├──────────────┤
低地址 ~0          │    code      │  机器码，只读
                   └──────────────┘
```

| 区 | 放什么 | 寿命 | 谁负责回收 |
|---|---|---|---|
| **stack** | 局部变量、函数参数 | 函数返回就失效 | 自动 |
| **heap** | malloc / calloc / realloc 分配的内存 | 直到 free | **程序员** |
| **static data** | 全局变量、static 变量、字符串字面量 | 整个程序 | 不用管 |
| **code** | 编译后的机器指令 | 整个程序 | 不用管 |

### 变量放在哪里（第 6 页）
```c
int varGlobal;                     // static data
int main() {
    int varLocal;                  // stack
    int *varDyn = malloc(sizeof(int));   // varDyn 本身在 stack，它指向的 4 字节在 heap
}
```

### Stack 怎么工作（第 7–8 页）
- 每调用一个函数，压入一个**栈帧**（stack frame），包含：调用者的返回位置、函数参数、局部变量
- **栈指针 SP** 指向当前（最低处）的栈帧
- 函数返回时，SP 移回去。**数据还留在那里（变成垃圾）**，下次调用函数会覆盖它
- 后进先出（LIFO），和函数调用的嵌套关系完全对应

### ⚠️ 永远不要返回局部变量的地址（第 9 页）
```c
int *getPtr() {
    int y = 3;
    return &y;      // y 所在的栈帧马上就要作废
}
int main() {
    int *stackAddr = getPtr();
    printf("%d", *stackAddr);   // 可能碰巧还是 3
    printf("%d", *stackAddr);   // 上一次 printf 调用覆盖了那块栈，变成垃圾
}
```
编译器会对此给出警告，**不要忽略警告**。

### Static data（第 11 页）
- 不随函数调用来来去去的数据：全局变量、字符串字面量
- ⚠️ 两种写法不一样：
  - `char *str = "hi";`：字符串 "hi" 在 **static data**，**不能修改**；str 是指向它的指针
  - `char str[] = "hi";`：在 **stack** 上建一个 3 字节的数组，把 "hi" 复制进去，可以修改

### Code（第 12 页）
程序的机器码也存在内存里（代码也是数据），通常只读。

---

## 2. 地址和字节序（第 14–17 页）

- 地址（指针）的大小取决于架构：32 位机器有 2³² 个地址
- 本课默认：**32 位机器、按字节编址、小端**

### 字节序（Endianness）
一个多字节的数，在内存里按什么顺序存它的各个字节。以 `0x0A0B0C0D` 存在地址 a 为例：

| 地址 | a | a+1 | a+2 | a+3 |
|---|---|---|---|---|
| **大端** | 0A | 0B | 0C | 0D |
| **小端** | 0D | 0C | 0B | 0A |

- 大端：高位字节在低地址（和书写顺序一致）
- 小端：低位字节在低地址
- x86、ARM、**RISC-V 都是小端**；网络协议用大端

### ⚠️ 常见误解（第 17 页）
- 字节序**只影响占多个字节的值**，char 不受影响
- 字节序说的是**在内存中怎么存**，不是数的表示法。97 永远是 `0b01100001`
- **数组元素的顺序不受影响**：`a[0]` 永远在 `a[1]` 前面，`&a[0]` 就是数组开头

---

## 3. 动态内存分配 ⭐（第 20–28 页）

### 为什么需要 heap
- 想要**持久**的内存（像 static 一样），但**大小编译时不知道**（比如读入文件、用户输入）
- stack 不行，因为栈帧在函数返回后就没了
- static 不行，因为大小编译时就定死了
- heap 从 stack 的对面开始，向 stack 方向增长，尽量不互相干扰

### sizeof 再说明（第 21–22 页）
- `sizeof` 返回的是"多少个 char 大小的单位"，`sizeof(char)` **永远是 1**
- 本课默认 char 是 1 字节，所以 sizeof 就是字节数
- `sizeof(a) / sizeof(int)` 可以求数组元素个数，但**只对同一个函数里、栈上定义的数组有效**。传给函数后就成了指针，这招失效。课上建议：**自己单独记录数组长度**

### malloc
```c
int *p = (int *) malloc(n * sizeof(int));
```
- 分配一块**连续的 n 字节**，**内容未初始化（是垃圾）**
- 返回指向开头的指针；**失败返回 NULL，必须检查**
- 不同次 malloc 得到的块不一定相邻
- 好习惯：
  - 用 `sizeof` 算大小，代码可移植
  - 强制类型转换（malloc 返回 `void *`），类型不匹配时更容易发现错误
- 分配后可以用数组语法 `p[i]` 或指针语法 `*(p + i)` 访问

### free
```c
free(p);
```
- 释放整块内存。内存有限，用完就还
- ⚠️ p 必须是 **malloc/calloc/realloc 当初返回的那个地址**，不能是中间某个位置
- ⚠️ 不能 free 已经 free 过的块，也不要 free NULL（课上这么说；实际上 C 标准规定 `free(NULL)` 什么都不做，是安全的）
- ⚠️ **别弄丢原始地址**：`p++` 之后就没法 free 了。要遍历就另用一个指针

### calloc
```c
int *p = (int *) calloc(5, sizeof(int));   // 5 个 int，全部初始化为 0
```
和 malloc 一样，但**会把内存清零**。参数是（元素个数，每个元素大小）。

### realloc
```c
p = realloc(p, new_size);
```
- 改变已分配块的大小，返回新指针（失败返回 NULL），原内容会被复制过去
- **可能搬到新地址**，所以**不要再用旧指针**

### 完整例子（第 28 页）
```c
#include <stdlib.h>
typedef struct { int x; int y; } point;

point *rect;
if (!(rect = (point *) malloc(2 * sizeof(point)))) {
    printf("Out of memory!\n");
    exit(1);                  // 检查 NULL
}
...                           // 这期间不要改 rect 本身
free(rect);
```

---

## 4. 常见内存错误 ⭐⭐（第 30–42 页）

### 两种崩溃
- **Segmentation Fault（段错误）**：访问了不属于这个程序的内存。61C 里很常见
- **Bus Error（总线错误）**：硬件层面的访问错误，比如不对齐的访问（在奇数地址读一个多字节的数）。比较少见

### 四大类错误

#### ① 使用未初始化的值（第 32 页）
```c
void foo(int *p) {
    int j;
    *p = j;          // j 是垃圾，被复制到 *p
}
void bar() {
    int i = 10;
    foo(&i);
    printf("i = %d\n", i);   // 打印垃圾
}
```

#### ② 使用不属于你的内存（第 33–37 页）

**对 NULL 解引用**：
```c
int findLastNodeValue(Node *head) {
    while (head->next != NULL)   // head 是 NULL 时直接 segfault，编译器不会警告
        head = head->next;
    return head->val;
}
```

**返回栈上数组的指针**：
```c
char *append(const char *s1, const char *s2) {
    char result[128];   // 在栈上
    ...
    return result;      // 函数返回后失效
}
```

**malloc 少了 `'\0'` 的空间 + free 顺序错**：
```c
person->name = malloc(sizeof(char) * strlen(name));      // ❌ 应该是 strlen(name) + 1
strcpy(person->name, name);
free(person);
free(person->name);    // ❌ person 已经释放了，不能再访问它的成员。两行要对调
```

**越界读写**：
```c
char *str = malloc(sizeof(char) * 10);
strncpy(str, name, 10);
str[10] = '\0';         // ❌ 只有 0–9，写到第 10 个越界了
```

**缓冲区溢出（buffer overflow）**：
```c
char buffer[1024];
int foo(char *str) {
    strcpy(buffer, str);    // str 超过 1024 字节就会写出界
}
```
这是一个**安全漏洞**，攻击者可以借此覆盖内存里的其他数据。

### 更安全的字符串函数（第 38–39 页）
带 `n` 的版本，最多处理 n 个字节：
- `strnlen(s, n)`
- `strncmp(s1, s2, n)`
- `strncpy(dst, src, n)`

```c
strncpy(buffer, str, ARR_LEN);
```
⚠️ 补充：`strncpy` 在 src 长度 ≥ n 时**不会自动补 `'\0'`**，需要自己在末尾补上。

#### ③ 释放无效的内存（第 40 页）
```c
int fnh = 0;
free(&fnh);          // ❌ free 栈上的变量

int *fum = malloc(4 * sizeof(int));
free(fum + 1);       // ❌ free 块的中间
free(fum);
free(fum);           // ❌ 重复 free
```

#### ④ 内存泄漏（第 41–42 页）
**分配了内存，却弄丢了指向它的指针，再也没法 free。**
```c
int *pi;
void foo() {
    pi = malloc(8 * sizeof(int));   // 覆盖了 main 里 malloc 的指针
    free(pi);
}
void main() {
    pi = malloc(4 * sizeof(int));
    foo();                          // 原来那 16 字节泄漏了
}
```
```c
plk = malloc(2 * sizeof(int));
plk++;             // 原始地址丢了，泄漏
```
- Java 有垃圾回收，C 没有
- 经验法则：**malloc 比 free 多，大概率有泄漏**
- 修改指针（自增、重新赋值）前，先想想是否还留着能用来 free 的原始地址

### 调试工具（第 43 页）
**Valgrind**：运行时检查内存错误的工具（Lab 1 第 4 题）。注意：**没有任何工具能保证找出所有内存 bug**。

---

## 5. 综合例子：字符串链表（第 45–49 页）

```c
struct Node {
    char *value;
    struct Node *next;
};
```

### 在头部插入
```c
node *addNode(char *s, node *list) {
    node *new = (node *) malloc(sizeof(struct Node));
    new->value = (char *) malloc(strlen(s) + 1);   // +1 给 '\0'
    strcpy(new->value, s);
    new->next = list;
    return new;
}

struct Node *theList = NULL;              // 必须能处理 NULL（空链表）
theList = addNode("end", theList);
theList = addNode("middle", theList);
theList = addNode("start", theList);      // start → middle → end → NULL
```
思考：`"start"` 这些字符串字面量在 **static data**；node 和复制出来的字符串在 **heap**；`theList`、`new`、`s` 这些指针变量在 **stack**。

### 删除头结点
```c
node *deleteNode(node *list) {
    node *temp = list->next;   // 先保存下一个
    free(list->value);         // 先 free 里面的字符串
    free(list);                // 再 free 节点本身
    return temp;
}
```
**顺序很重要**：如果先 `free(list)`，就不能再访问 `list->value` 和 `list->next` 了。

### 课后思考
怎么实现：在尾部追加、释放整个链表、合并两个链表、按字母排序？

---

## 6. 附加：malloc 内部怎么管理 heap（第 52–56 页，了解即可）

- 大量大小不一的 malloc / free 之后，heap 里会出现零碎的空闲块，这叫**碎片**（fragmentation）
- K&R 第 8.7 节的实现：用链表串起所有空闲块，每块记录自己的大小；free 时把块放回链表，并和相邻的空闲块合并
- malloc 选哪个空闲块：
  - **Best-fit**：选能放下的最小块。浪费少，但慢，而且会留下很多碎块
  - **First-fit**：从头找，第一个够大的就用。快，但小块会堆积在前面
  - **Next-fit**：像 first-fit，但从上次结束的位置继续找。快，小块不会集中在前面

---

## 7. 一页速记

- 四个区：stack（局部，自动）、heap（malloc，手动 free）、static（全局和字面量）、code
- **不要返回局部变量或栈上数组的地址**
- `char *s = "hi"` 在 static 区不可改；`char s[] = "hi"` 在栈上可改
- 小端：低位字节在低地址；只影响多字节值；数组顺序不变
- malloc：未初始化、检查 NULL、用 sizeof；calloc 会清零；realloc 可能搬家
- free：只能 free 原始地址，只能 free 一次，free 后不能再用
- 字符串分配要 `strlen + 1`
- 四类错误：未初始化、用了不属于你的内存、无效 free、泄漏
- 先 free 内部再 free 外部（先 `list->value` 再 `list`）

---

## 自测题

1. 下面每个变量（以及它指向的数据）分别在哪个区？
   ```c
   int g = 5;
   int main() {
       char *a = "abc";
       char b[] = "abc";
       int *c = malloc(sizeof(int));
       static int d = 0;
   }
   ```
2. 找出这段代码的所有内存错误：
   ```c
   char *dup(char *s) {
       char *r = malloc(strlen(s));
       strcpy(r, s);
       return r;
   }
   int main() {
       char *x = dup("hello");
       x++;
       free(x);
   }
   ```
3. 写一个 `void freeList(node *list)`，释放整个字符串链表。
4. 小端机器上，`int x = 0x12345678;` 存在地址 0x100。`*(char *)0x100` 是多少？
5. 为什么 `realloc` 之后不能继续用旧指针？

<details>
<summary>答案</summary>

1. g：static data；a：指针在 stack，"abc" 在 static data；b：整个数组在 stack；c：指针在 stack，指向的 4 字节在 heap；d：static data（static 局部变量也放在 static 区）
2. ① `malloc(strlen(s))` 少了 1 字节给 `'\0'`，strcpy 越界写；② `x++` 后丢了原始地址，`free(x)` 释放的是块中间，错误；③ 原始块因此泄漏
3. ```c
   void freeList(node *list) {
       while (list != NULL) {
           node *next = list->next;
           free(list->value);
           free(list);
           list = next;
       }
   }
   ```
4. **0x78**（小端：最低位字节存在最低地址）
5. realloc 可能把数据搬到新地址并释放旧块，旧指针就成了悬空指针

</details>
