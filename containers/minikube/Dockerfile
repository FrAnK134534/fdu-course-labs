# 步骤 1: 选择一个官方的、轻量级的 Python 镜像作为基础
# python:3.9-slim 提供了完整的 Python 3.9 运行环境，且体积较小
FROM python:3.9-slim

# 步骤 2: 在镜像内部创建一个工作目录
# 后续的操作都会在这个目录下进行
WORKDIR /app

# 步骤 3: 将您当前文件夹下的 Python 脚本复制到镜像的工作目录中
# 第一个 "." 代表当前文件夹，第二个 "." 代表镜像中的工作目录 /app
COPY my_server.py .

# 步骤 4: 告诉 Docker，这个容器在运行时会监听 8000 端口
# 这主要起到一个声明作用，方便使用者了解
EXPOSE 8000

# 步骤 5: 定义容器启动时要执行的命令
# ["python", "-u", "my_server.py"] 表示运行 "python -u my_server.py"
# -u 参数可以确保 Python 的输出（比如 print 语句）能立刻显示出来，方便调试
CMD ["python", "-u", "my_server.py"]