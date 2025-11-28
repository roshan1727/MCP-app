import json
import logging
import os
from urllib.parse import quote
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from gen_ai_hub.proxy.langchain.openai import ChatOpenAI
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain.schema import HumanMessage, AIMessage

logging.basicConfig(level=logging.INFO)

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
 
llm = ChatOpenAI(deployment_id=LLM_DEPLOYMENT_ID,
                 model_name="gpt-4",
                 temperature=0.1,
                 max_tokens=2000)

def agentExec(prompted_input, session_id, context_type, memory):
    try:
        password = quote("Ar6OcvNGbm9skSB.0gcUJrbtUkdfJvKPQSrxJb4ffpclLwrb4PKiT3kHCzJ-lJ-7MrMFDxT0cD30aDR9Pofqr2SqoL_BT74GOE7V19mvbK-uBvnec2w_jurN2EhXDHNx")  
        engine = (
            f"hana://SIERRA_DEMO_HDI_DB_1_EEMWFPYDGFO8L1ADXTTJZ0BN7_RT:{password}"
            "@fdddfefe-e600-4b7f-b032-4f8fd05ec060.hna0.prod-us10.hanacloud.ondemand.com:443"
        )

        session_db = SQLDatabase.from_uri(engine)
        getSessionData = (
            f""" SELECT * FROM "SIERRA_DEMO_HDI_DB_1"."SESSIONINFO" """
            f""" WHERE SESSIONID = '{session_id}' FOR JSON """
        )

        record = session_db.run(getSessionData, 'cursor').fetchall()

    except Exception as e:
        return f"error db connection {e}"

    if len(record) != 1:
        return "error: session record not found"

    record = json.loads(record[0][0])[0]
    logging.info(f"Session record: {record}")

    try:
        tabledata = record['TABLE_LIST']
        if isinstance(tabledata, str):
            tabledata = [t.lower() for t in tabledata.split(',')]

        db = SQLDatabase.from_uri(
            record["ENGINE"],
            schema=record['SCHEMA'],
            include_tables=tabledata
        )

        toolkit = SQLDatabaseToolkit(db=db, llm=llm)

        agent_executor = create_sql_agent(
            llm=llm,
            toolkit=toolkit,
            agent_type="openai-tools",
            verbose=True,
            memory=memory,
            return_intermediate_steps=True,
            max_iterations=15,
            early_stopping_method="generate",
            handle_parsing_errors=True
        )

        result = agent_executor.invoke({'input': prompted_input})

        if memory:
            memory.chat_memory.add_message(HumanMessage(content=prompted_input))
            memory.chat_memory.add_message(AIMessage(content=result.get("output", "")))

        return result["output"]

    except Exception as e:
        return f"error_agent_context: {str(e)}"