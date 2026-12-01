from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

client = MongoClient("mongodb://localhost:27017")

print("Version MongoDB :", client.server_info()["version"])

client.drop_database("area")
db = client["area"]

users = db["users"]
workflows = db["workflows"]
runs = db["runs"]
events = db["events"]

print("db ready.")

alice_id = users.insert_one({"name": "alice"}).inserted_id

wf_a_id = workflows.insert_one({
    "owner_id": alice_id,
    "name": "Worflow A",
    "definition": {"nodes": [
        {"id": "trigger", "type": "new_mail"},
        {"id": "node_1", "type": "send_mail"},
    ]},
}).inserted_id

workflows.insert_one({
    "owner_id": alice_id,
    "name": "Workflow B",
    "definition": {"nodes": [
        {"id": "trigger", "type": "new_file"},
        {"id": "node_1", "type": "post_message"},
    ]},
})

runs.insert_one({"workflow_id": wf_a_id, "status": "success"})

print("Données insérées :", users.count_documents({}), "users,",
      workflows.count_documents({}), "workflows,",
      runs.count_documents({}), "run")

results = workflows.aggregate([
    {"$match": {"definition.nodes.type": "send_mail"}},
    {"$lookup": {
        "from": "users",
        "localField": "owner_id",
        "foreignField": "_id",
        "as": "owner",
    }},
    {"$unwind": "$owner"},
])

for wf in results:
    print("Trouvé :", wf["name"], "- propriétaire :", wf["owner"]["name"])

events.create_index([("hook_id", 1), ("external_event_id", 1)], unique=True)

events.insert_one({"hook_id": 1, "external_event_id": "msg-42"})
print("1er événement msg-42 inséré")

try:
    events.insert_one({"hook_id": 1, "external_event_id": "msg-42"})
    print("ERREUR : le doublon a été accepté")
except DuplicateKeyError:
    print("Doublon refusé par la base")

print("Nombre d'événements :", events.count_documents({}))