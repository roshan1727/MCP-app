from gen_ai_hub.proxy.langchain.openai import ChatOpenAI
import os

os.environ[
    'AICORE_CLIENT_ID'] = "sb-42a29a03-b2f4-47de-9a41-e0936be9aaf5!b256749|aicore!b164"
os.environ[
    'AICORE_AUTH_URL'] = "https://gen-ai.authentication.us10.hana.ondemand.com"
os.environ[
    'AICORE_CLIENT_SECRET'] = "b5e6caee-15aa-493a-a6ac-1fef0ab6e9fe$Satg7UGYPLsz5YYeXefHpbwTfEqqCkQEbasMDPGHAgU="
os.environ['AICORE_RESOURCE_GROUP'] = "default"
os.environ[
    'AICORE_BASE_URL'] = "https://api.ai.prod.us-east-1.aws.ml.hana.ondemand.com/v2"


LLM_DEPLOYMENT_ID = "d38dd2015862a15d"

llm = ChatOpenAI(
    deployment_id=LLM_DEPLOYMENT_ID,
    model_name="gpt-4",
    temperature=0.1,
    max_tokens=2000
)