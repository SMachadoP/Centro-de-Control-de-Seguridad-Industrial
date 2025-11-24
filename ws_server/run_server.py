import uvicorn

def main():
    uvicorn.run(
        "ws_server.server:app",
        host="0.0.0.0",
        port=9000,
        reload=False,  # Puedes poner True si quieres autoreload (requiere 'watchgod')
        workers=1,
    )

if __name__ == "__main__":
    main()