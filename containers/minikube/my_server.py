from http.server import BaseHTTPRequestHandler, HTTPServer
from socket import gethostname
from datetime import datetime

# 定义处理请求的类
class RequestHandler(BaseHTTPRequestHandler):
    # 处理 GET 请求
    def do_GET(self):
        # 设置响应状态码为 200（表示成功）
        self.send_response(200)
        
        # 设置响应头，表明返回的内容是 HTML 格式，字符编码为 UTF-8
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        
        # 获取当前主机名
        hostname = gethostname()
        
        # 获取当前时间
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 构建响应内容
        response_content = f"<h1>当前主机名：{hostname}</h1><h2>当前时间：{current_time}</h2>"
        
        # 发送响应内容给客户端
        self.wfile.write(response_content.encode('utf-8'))

# 设置服务器的地址和端口
server_address = ('', 8000)

# 创建 HTTP 服务器，并绑定到指定地址和端口
httpd = HTTPServer(server_address, RequestHandler)

# 启动服务器，开始监听客户端请求
print('服务器已启动...')
httpd.serve_forever()
