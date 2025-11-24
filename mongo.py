import pymongo
from bson.objectid import ObjectId

class MongoDBHelper:
    def __init__(self, collection=''):
        try:
            # Use environment variables or configuration files for sensitive data
            uri = "mongodb+srv://root:root@cluster0.r2qxqny.mongodb.net/?retryWrites=true&w=majority"
            client = pymongo.MongoClient(uri)
            self.db = client['Finalproject']
            self.collection = self.db[collection]
            print("MongoDB Connected...")
        except Exception as e:
            print(f"Error connecting to MongoDB: {e}")

    def insert(self, document):
        try:
            result = self.collection.insert_one(document)
            print("Document inserted...", result)
            return result
        except Exception as e:
            print(f"Error inserting document: {e}")

    def delete(self, query):
        try:
            result = self.collection.delete_one(query)
            print("Document deleted...", result.deleted_count)
        except Exception as e:
            print(f"Error deleting document: {e}")

    def fetch(self, query="", limit=None):
        try:
            if limit is not None:
                documents = self.collection.find(query).limit(limit)
            else:
                documents = self.collection.find(query)
            return list(documents)
        except Exception as e:
            print(f"Error fetching documents: {e}")
            return []

    def update(self, document, query):
        try:
            update_query = {'$set': document}
            result = self.collection.update_one(query, update_query)
            print("Updated document...", result.modified_count)
        except Exception as e:
            print(f"Error updating document: {e}")

    def count(self, query):
        try:
            count = self.collection.count_documents(query)
            return count
        except Exception as e:
            print(f"Error counting documents: {e}")
            return 0
