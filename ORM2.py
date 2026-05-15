from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import DateTime, func, String, Float, select
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker,AsyncSession
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pydantic import BaseModel
app=FastAPI()
#1.创建异步引擎
ASYNC_DATABASE_URL="mysql+aiomysql://root:123456@localhost:3306/fastapi?charset=utf8"

async_engine=create_async_engine(
    ASYNC_DATABASE_URL,
    echo=True,#可选，输出sql日志
    pool_size=3,#活跃连接池数量
    max_overflow=10 #允许额外的连接数
)

#需求：查询功能的接口，查询图书->依赖注入，先创建依赖项获取数据库会话+Depends 注入路由处理函数
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine, #绑定数据库引擎
    class_ = AsyncSession,#指定会话类
    expire_on_commit=False #提交会话不过期，不会重新查询数据库，增加效率
)

#2.定义模型类:基类+表对应的模型类
#基类：创建时间、更新时间；书籍表：id、书名、作者、价格、出版社
#基类
class Base(DeclarativeBase):
    create_time:Mapped[datetime] = mapped_column(DateTime,insert_default=func.now(),default=func.now(),comment="创建时间")
    update_time:Mapped[datetime] = mapped_column(DateTime,insert_default=func.now(),default=func.now(),onupdate=func.now(),comment="修改时间")

#模型类
class Book(Base):
    __tablename__ = "book"  #给表起名字
    id:Mapped[int]=mapped_column(primary_key=True,comment="书籍id")
    bookname:Mapped[str] = mapped_column(String(255),comment="书名id")
    author:Mapped[str] = mapped_column(String(255),comment="作者")
    price:Mapped[float]=mapped_column(Float,comment="价格")
    publisher:Mapped[str]=mapped_column(String(255),comment="出版社")

#依赖项,一些共有的东西
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session  #返回数据库会话给路由处理函数
            await session.commit()  #提交事务
        except Exception:
            await session.rollback()  #有异常，回滚
            raise
        finally:
            await session.close()  #关闭会话


@app.get("/book/books")
async def get_book_list(db:AsyncSession = Depends(get_db)):
     #查询
     # result =await db.execute(select(Book)) #查询book类表中的数据,await指的是要异步操作
     # book = result.scalars().all() #获取所有查询返回的结果
     # return book
     result = await db.execute(select(Book))  #查询 返回ORM对象
 #    book = result.scalars().all() #获取所有
 #    book = result.scalars().first()  #获取第一个数据
     book = await db.get(Book,2)  #获取单条数据-》根据主键
     return book


###终端停止运行：Ctrl + C
###重新运行：uvicorn ORM:app --reload。。。uvicorn 文件名:app对象名 --reload

#需求：路径参数书籍id
@app.get("/book/get_book/{book_id}")
async def get_book_list(book_id:int,db:AsyncSession = Depends(get_db)):
    result = await db.execute(select(Book).where(Book.id==book_id))
    book = result.scalar_one_or_none() #没有数据返回0，有数据返回匹配项
    return book


#需求：条件是价格大于等于200
#like()模糊查询, %任意个字符 _单个字符
#& | ~ 与或非
#in_()包含

@app.get("/book/search_book")
async def get_book_search(db:AsyncSession = Depends(get_db)):
    # result = await db.execute(select(Book).where(Book.price>100))
    # book = result.scalar_one_or_none()
    # return book

    #书籍id列表,数据库里面的id如果在书籍id列表里面,就返回,包含查询
    id_list=[1,3,5,7]
    # 查找图书，作者以施开头的
   # result = await db.execute(select(Book).where((Book.author.like("施%"))&(Book.price>200)))
    result = await db.execute(select(Book).where(Book.id.in_(id_list)))
    book = result.scalar_one_or_none()
    return book


#聚合查询
@app.get("/book/count")
async def get_count(db:AsyncSession=Depends(get_db)):
    #聚合查询:select(func.方法名(模型类.属性))
  #  result=await db.execute(select(func.count(Book.id)))
 # result = await db.execute(select(func.maxt(Book.price)))
 #   result = await db.execute(select(func.sum(Book.price)))
    result = await db.execute(select(func.avg(Book.price)))
    num = result.scalar()  #用来提取一个数值--标量值
    return num

#需求:分页查询
@app.get("/book/get_book_list")
async def get_book_list(
        page: int = 1,
        page_size: int = 1,
        db:AsyncSession=Depends(get_db)
):
    #(页码-1)*每页数量
    #offset:跳过的记录数,limit:每页的记录数
    skip=(page-1)*page_size
    result = await db.execute(select(Book).offset(skip).limit(page_size))
    books = result.scalars().all()
    return books

#增加数据到数据库,图书信息(id\书名\作者\价格\出版社\)
#用户输入--参数--请求体参数

class BookBase(BaseModel):
    id:int
    bookname:str
    author:str
    price:float
    publisher:str

@app.post("/book/add_book")
async def add_book(
        book:BookBase,
        db:AsyncSession=Depends(get_db)
):
      #定义ORM对象,add,commit
      #Book模型类转ORM对象
      book_obj= Book(**book.__dict__)

      db.add(book_obj)
      await db.commit()

      return book_obj

#需求:更新,先查再改
#设计思路:路径参数书籍id:作用是查找;请求体参数:作用是新数据(书名\作者\价格\出版社)

#定义pydantic类型,新建模型类
class BookUpdata(BaseModel):
    bookname:str
    author:str
    price:float
    publisher:str

@app.put("/book/updata_book/{book_id}")
async def update_book(
        book_id:int,
        data:BookUpdata,
        db:AsyncSession=Depends(get_db)
):
    #先查在改
    #1\查找图书
    db_book= await db.get(Book,book_id)
    #如果未找到 抛出异常
    if db_book is None:
        raise HTTPException(
            status_code=404,
            detail="查无此书"
        )
    #找到了,修改更新
    db_book.bookname=data.bookname
    db_book.author=data.author
    db_book.price=data.price
    db_book.publisher=data.publisher
    #提交到数据库

    await db.commit()
    return db_book

#删除
@app.delete("/book/delete_book/{book_id}")
async def delete_book(
        book_id:int,
        db:AsyncSession=Depends(get_db)
):
        #先查后删
        db_book= await db.get(Book,book_id)
        if db_book is None:
            raise HTTPException(
                status_code=404,
                detail="查无此书,删除异常"
            )
        await db.delete(db_book)
        await db.commit()

        return {"msg":"删除成功"}
