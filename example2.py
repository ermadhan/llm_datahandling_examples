# Warning control
import warnings
warnings.filterwarnings('ignore')

import logging
logger = logging.getLogger()
logger.setLevel(logging.CRITICAL)

import json

from unstructured.chunking.title import chunk_by_title
from unstructured.partition.epub import partition_epub
from unstructured.staging.base import dict_to_elements

import chromadb

print("Demo image: images/winter-sports-cover.png")
print("Demo image: images/winter-sports-toc.png")
filename = "example_files/winter-sports.epub"

elements_json = [
    element.to_dict()
    for element in partition_epub(filename=filename, languages=["eng"])
]

hockey_titles = [
    x for x in elements_json
    if x["type"] == "Title" and "hockey" in x["text"].lower()
]
print(json.dumps(hockey_titles, indent=2))

chapters = [
    "THE SUN-SEEKER",
    "RINKS AND SKATERS",
    "TEES AND CRAMPITS",
    "ICE-HOCKEY",
    "SKI-ING",
    "NOTES ON WINTER RESORTS",
    "FOR PARENTS AND GUARDIANS",
]

chapter_ids = {}
for element in elements_json:
    for chapter in chapters:
        if chapter in element["text"] and element["type"] == "Title":
            chapter_ids[element["element_id"]] = chapter
            break

print(json.dumps(chapter_ids, indent=2))

chapter_to_id = {v: k for k, v in chapter_ids.items()}
ice_hockey_id = chapter_to_id.get("ICE-HOCKEY")
ice_hockey_elements = [
    x for x in elements_json
    if x.get("metadata", {}).get("parent_id") == ice_hockey_id
]
if ice_hockey_elements:
    print(json.dumps(ice_hockey_elements[0], indent=2))
else:
    print("No elements found under ICE-HOCKEY")

client = chromadb.PersistentClient(path="chroma_tmp", settings=chromadb.Settings(allow_reset=True))
client.reset()

collection = client.create_collection(
    name="winter_sports",
    metadata={"hnsw:space": "cosine"}
)

for element in elements_json:
    parent_id = element.get("metadata", {}).get("parent_id")
    chapter = chapter_ids.get(parent_id, "")
    collection.add(
        documents=[element["text"]],
        ids=[element["element_id"]],
        metadatas=[{"chapter": chapter}]
    )

results = collection.peek()
print(results["documents"])

result = collection.query(
    query_texts=["How many players are on a team?"],
    n_results=2,
    where={"chapter": "ICE-HOCKEY"},
)
print(json.dumps(result, indent=2))

elements = dict_to_elements(elements_json)

chunks = chunk_by_title(
    elements,
    combine_text_under_n_chars=100,
    max_characters=3000,
)

print(json.dumps(chunks[0].to_dict(), indent=2))

print(len(elements))

print(len(chunks))
