from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import FileResponse
import os
import dashscope
from dashscope import Generation

# 创建FastAPI应用
app = FastAPI(title="Customer Service Bot")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")

# 设置DashScope API Key
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY", "sk-165ab09e62e94f41abc7ba4b5ed46a01")

# 定义请求模型
class ChatRequest(BaseModel):
    message: str

# 定义响应模型
class ChatResponse(BaseModel):
    reply: str

# 模拟回复函数（作为后备）
def get_mock_response(message):
    """模拟客服机器人回复"""
    message = message.lower()
    
    if "你好" in message:
        return "你好！我是智能客服助手，很高兴为你服务。"
    elif "订单" in message:
        return "关于订单问题，您可以在个人中心查看订单状态。"
    elif "退款" in message:
        return "关于退款问题，您需要在收到商品后7天内申请。"
    elif "发货" in message:
        return "您的订单一般会在1-3个工作日内发货。"
    else:
        return f"感谢您的咨询。您的问题是：{message}"

# 调用阿里千问大模型
def get_qwen_response(message):
    """调用阿里千问大模型获取回复"""
    try:
        # 检查API Key是否设置
        if dashscope.api_key == "您的API Key":
            return "请在app.py文件中设置正确的DashScope API Key，以使用阿里千问大模型。"
        
        response = Generation.call(
            model="qwen-turbo",  # 可以根据需要选择其他模型，如qwen-plus
            messages=[
                {
                    "role": "system",
                    "content": "你是一个专业的客服机器人，使用中文回答用户的问题。请提供详细、准确的回答。"
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        if response.status_code == 200:
            return response.output.text
        else:
            return f"调用千问模型失败: {response.message}"
    except Exception as e:
        # 发生错误时使用模拟回复
        error_msg = f"调用千问模型失败: {str(e)}"
        print(error_msg)
        return get_mock_response(message)

@app.get("/")
async def root():
    """重定向到静态页面"""
    return FileResponse("static/index.html")

@app.post("/chat")
async def chat(request: ChatRequest):
    """
    处理聊天请求
    接收用户消息，调用阿里千问大模型，返回回复
    """
    try:
        # 调用阿里千问大模型
        reply = get_qwen_response(request.message)
        
        return ChatResponse(reply=reply)
        
    except Exception as e:
        # 错误处理
        error_msg = f"处理请求时出错: {str(e)}"
        return ChatResponse(reply=error_msg)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
