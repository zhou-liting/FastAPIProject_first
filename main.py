from fastapi import FastAPI,Path,Query,HTTPException,Depends
from pydantic import BaseModel,Field
from fastapi.responses import HTMLResponse
from fastapi.responses import FileResponse
from pydantic import BaseModel

#创建FastAPI实例
app = FastAPI()

#定义路径接口
#async是异步，异步函数
@app.get("/")
async def root():
    return {"message": "Hello World666"}


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}

#访问/hello 响应结果msq:你好 FastAPI

@app.get("/hello")
async def get_hello():
    return {"message": "你好，fastAPI"}



@app.get("/book/{id}")
async def get_book(id:int=Path(...,gt=0,lt=101,description="书籍id,取值范围1-100")):
    return {"id":id,"title":f"这是第{id}本书"}

#需求：查找书籍的作者，路径参数，name，长度范围2-10
@app.get("/author/{name}")
async def get_name(name:str=Path(...,max_length=10,min_length=2)):
    return {"mag":f"这是{name}的信息"}

#练习
@app.get("/news/{id}")
async def get_newsid(id:int=Path(...,gt=1,lt=101)):
    return {"id":id}
@app.get("/newsname/{name}")
async def get_newname(name:str=Path(...,max_length=10,min_length=2)):
    return {"msg":f"新闻名字是{name}"}

#需求：查询新闻-》分页，skip:跳过的记录数，limit：返回的记录数 10
@app.get("/news_/news_list")
async def get_news_list(
        skip:int=Query(0,description="跳过的记录数",lt=101),
        limit:int=Query(10,description="返回的记录数",lt=101)

):#给查询参数赋予默认参数值
    return {"skip":skip,"limit":limit}

#练习
@app.get("/books/chaxun")
async def get_books_price(
        catagory:str=Query("Python开发",min_length=5,max_length=255),
        id:int=Query(...,gt=50,lt=101),
):
    return {"catagory":catagory,"id":id}

#注册：用户名和密码-》str
class User(BaseModel):
    username: str=Field(default="张三",min_lengh=2,max_lenth=10,description="用户名，长度要求2-10个字")
    password: str=Field(...,min_length=3,max_length=30)

@app.post("/register/")
async def register(user:User):
       return user

#新增图书联系
class Book(BaseModel):
    name:str=Field(...,min_length=2,max_length=20)
    author:str=Field(min_length=2,max_length=10)
    output:str=Field(default="黑马出版社",min_length=2,max_length=10)
    price:float=Field(...,gt=0)

@app.post("/add/")
async def add_book(book:Book):
    return book

#响应HTML格式，设置响应类为HTMLResponse，当前接口即可返回HTML内容
@app.get("/html",response_class=HTMLResponse)
async def get_html():
    return "<h1>这是一级标题</h1>"

#接口：返回一张图片内容
@app.get("/file")
async def get_file():
    path="./files/狗狗.jpg"
    return FileResponse(path)

#需求：新闻接口->响应数据格式 id title content，约定一个类型，必须响应这个类型
class News(BaseModel):
    id:int
    title:str
    content:str

@app.get("/newss/{id}",response_model=News)
async def get_news(id:int):
    return {
        "id":id,
        "title":f"这是第{id}本书",
        "content":"这是一本好书"
    }

#需求：按id查询新闻->1-6
@app.get("/newsss/{id}")
async def get_newss(id:int):
    id_list=[1,2,3,4,5,6]
    if id not in id_list:
        raise HTTPException(status_code=404,detail="您查找的新闻不存在")
    return {"id":id}

#中间件使用，按代码顺序自下而上
@app.middleware("http")
async def middleware1(request,call_next):
    print("中间件1开始处理--start")
    response = await call_next(request)
    print("中间件1结束--end")
    return response


@app.middleware("http")
async def middleware2(request,call_next):
    print("中间件2 start")
    response = await call_next(request)
    print("中间件2 end")
    return response

#需求：分页参数逻辑共用：新闻列表和用户列表
#依赖项构建完成
async def common_parameters(
        skip:int=Query(0,ge=0),
        limit:int=Query(10,le=60)
):
    return {"skip":skip,"limit":limit}

#3.声明依赖项，依赖注入
@app.get("/tingzi/news_list")
async def get_tingzi(commons=Depends(common_parameters)):
    return commons

@app.get("/user/hello")
async def get_user(commons=Depends(common_parameters)):
    return commons