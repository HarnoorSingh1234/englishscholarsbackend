from main import app
from mangum import Mangum

handler = Mangum(app, lifespan="off")


def lambda_handler(event, context):
    return handler(event, context)
