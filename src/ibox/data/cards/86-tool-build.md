# 编译构建（gcc / cmake / ninja / dotnet）

## 编译器在哪、什么版本
- id: gcc-where
- 别名: gcc版本,编译器在哪,gcc在哪,c编译器,g++版本
- 作用: 看用的是哪个 gcc（MinGW、Strawberry Perl、MSYS2 里可能各有一个）
- 风险: 只读
- 工具: gcc
- 格: 定位

### 通用
- 命令: gcc, g++
- 用法: `where.exe gcc` / `gcc --version` / `gcc -dumpmachine`
- 示例: `where.exe gcc; gcc -dumpmachine`
- 拆解: `where.exe gcc` PATH 里所有 gcc，第一个生效; `-dumpmachine` 目标平台，如 x86_64-w64-mingw32
- 踩坑: Strawberry Perl 会自带一套 gcc 并加进 PATH，可能和你装的 MinGW 打架

## 编译一个 C / C++ 文件
- id: gcc-compile
- 别名: 编译c文件,编译cpp,gcc编译,生成exe
- 作用: 把一个源文件编译成可执行文件
- 风险: 修改
- 工具: gcc
- 格: 日常

### 通用
- 命令: gcc, g++
- 用法: `gcc <源文件.c> -o <程序名> -Wall -g`
- 示例: `g++ <源文件.cpp> -o <程序名> -Wall -O2 -std=c++17`
- 拆解: `-o` 输出文件名; `-Wall` 打开常见警告; `-g` 带调试信息; `-O2` 优化; `-std=c++17` C++ 标准版本
- 撤销: 产物是新文件，删掉即可
- 踩坑: 看编译器会搜哪些头文件目录：`gcc -xc -E -v NUL`

## CMake：配置并构建
- id: cmake-build
- 别名: cmake编译,cmake构建,cmake配置,build目录
- 作用: 按 CMakeLists.txt 生成构建文件并编译
- 风险: 修改
- 工具: cmake
- 格: 日常

### 通用
- 命令: cmake
- 用法: `cmake -S . -B build -G Ninja` 然后 `cmake --build build`
- 示例: `cmake -S . -B build -G Ninja`
- 拆解: `-S .` 源码目录; `-B build` 构建目录，所有产物都放这里; `-G Ninja` 用 Ninja 作生成器; `--build build` 真正编译
- 撤销: 所有产物都在 build 目录，删掉整个 build 即可重来
- 踩坑: 改了生成器或编译器要先删 build 目录；看可用的生成器 `cmake --help`

## CMake / Ninja 版本与可用目标
- id: cmake-info
- 别名: cmake版本,ninja版本,有哪些目标,ninja targets
- 作用: 看 cmake、ninja 的版本，构建目录里有哪些目标
- 风险: 只读
- 工具: cmake
- 格: 定位

### 通用
- 命令: cmake, ninja
- 用法: `cmake --version` / `ninja --version` / `ninja -C build -t targets`
- 示例: `cmake --version; ninja --version`
- 拆解: `-C build` 进入构建目录再执行; `-t targets` 列出能构建的目标
- 踩坑: CMake 缓存（编译器选择等）在 build\CMakeCache.txt

## .NET SDK 与运行时
- id: dotnet-info
- 别名: dotnet版本,.net sdk,dotnet运行时,dotnet --info
- 作用: 看装了哪些 .NET SDK 和运行时
- 风险: 只读
- 工具: dotnet
- 格: 定位

### 通用
- 命令: dotnet
- 用法: `dotnet --list-sdks` / `dotnet --list-runtimes` / `dotnet --info`
- 示例: `dotnet --list-sdks; dotnet --list-runtimes`
- 拆解: `--list-sdks` 用来开发的 SDK; `--list-runtimes` 运行程序需要的运行时; 项目用哪个 SDK 看目录里的 global.json
- 踩坑: 旧 SDK 会一直堆着；卸载用「设置 → 应用」或 winget

## .NET 新建、构建、运行项目
- id: dotnet-run
- 别名: dotnet new,dotnet build,dotnet run,新建c#项目
- 作用: 新建一个 .NET 项目并构建、运行
- 风险: 修改
- 工具: dotnet
- 格: 日常

### 通用
- 命令: dotnet
- 用法: `dotnet new console -o <目录>` / `dotnet build` / `dotnet run`
- 示例: `dotnet new console -o <目录>`
- 拆解: `new console` 用控制台模板; `-o` 输出目录; `build` 编译到 bin\; `run` 编译并运行
- 撤销: 新建的项目是一个文件夹；构建产物在 bin 与 obj，删掉即可
- 踩坑: NuGet 包缓存在 `~\.nuget\packages`，看位置用 `dotnet nuget locals all --list`
