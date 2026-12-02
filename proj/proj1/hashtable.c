#include "hashtable.h"
#include <stdlib.h>

/*
 * This creates a new hash table of the specified size and with
 * the given hash function and comparison function.
 */
HashTable *createHashTable(int size, unsigned int (*hashFunction)(void *),
                           int (*equalFunction)(void *, void *)) {
  int i = 0;
  HashTable *newTable = malloc(sizeof(HashTable));
  newTable->size = size;
  newTable->data = malloc(sizeof(struct HashBucket *) * size);
  for (i = 0; i < size; ++i) {
    newTable->data[i] = NULL;
  }
  newTable->hashFunction = hashFunction;
  newTable->equalFunction = equalFunction;
  return newTable;
}

/*
 * This inserts a key/data pair into a hash table.  To use this
 * to store strings, simply cast the char * to a void * (e.g., to store
 * the string referred to by the declaration char *string, you would
 * call insertData(someHashTable, (void *) string, (void *) string).
 * Because we only need a set data structure for this spell checker,
 * we can use the string as both the key and data.
 */
void insertData(HashTable *table, void *key, void *data) {
  // -- TODO --
  // HINT:
  // 1. Find the right hash bucket location with table->hashFunction.
  // 2. Allocate a new hash bucket struct.
  // 3. Append to the linked list or create it if it does not yet exist. 

  int index = table->hashFunction(key) % table->size;

  struct HashBucket* node = malloc(sizeof(*node));
  if (node == NULL) {
    exit(1);
  }
  node->data = data;
  node->key = key;
  node->next = NULL;
  
  struct HashBucket* head = table->data[index];

  if(head == NULL){
    table->data[index] = node;
  }else{
    struct HashBucket* curr = head;
    while(curr -> next != NULL){
      curr = curr->next;
    }
    curr->next = node;
  }

}

/*
 * This returns the corresponding data for a given key.
 * It returns NULL if the key is not found. 
 */
void *findData(HashTable *table, void *key) {
  // -- TODO --
  // HINT:
  // 1. Find the right hash bucket with table->hashFunction.
  // 2. Walk the linked list and check for equality with table->equalFunction.

  int index = table->hashFunction(key) % table->size;
  struct HashBucket* curr = table->data[index];

  while(curr != NULL){
    if(table->equalFunction(key, curr->key)){
      return curr->data;
    }
    curr = curr->next;
  }

  return NULL;
}
