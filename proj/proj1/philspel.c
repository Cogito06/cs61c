/*
 * Include the provided hash table library.
 */
#include "hashtable.h"

/*
 * Include the header file.
 */
#include "philspel.h"

/*
 * Standard IO and file routines.
 */
#include <stdio.h>

/*
 * General utility routines (including malloc()).
 */
#include <stdlib.h>

/*
 * Character utility routines.
 */
#include <ctype.h>

/*
 * String utility routines.
 */
#include <string.h>

/*
 * This hash table stores the dictionary.
 */
HashTable *dictionary;
void flushWord(char *word);

/*
 * The MAIN routine.  You can safely print debugging information
 * to standard error (stderr) as shown and it will be ignored in 
 * the grading process.
 */
int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "Specify a dictionary\n");
    return 0;
  }
  /*
   * Allocate a hash table to store the dictionary.
   */
  fprintf(stderr, "Creating hashtable\n");
  dictionary = createHashTable(2255, &stringHash, &stringEquals);

  fprintf(stderr, "Loading dictionary %s\n", argv[1]);
  readDictionary(argv[1]);
  fprintf(stderr, "Dictionary loaded\n");

  fprintf(stderr, "Processing stdin\n");
  processInput();

  /*
   * The MAIN function in C should always return 0 as a way of telling
   * whatever program invoked this that everything went OK.
   */
  return 0;
}

/*
 * This should hash a string to a bucket index.  Void *s can be safely cast
 * to a char * (null terminated string) and is already done for you here 
 * for convenience.
 */
unsigned int stringHash(void *s) {
  char *string = (char *)s;
  unsigned int hash = 0;

  while(*string != '\0'){
    hash = hash * 31 + (unsigned char)*string;
    string ++;
  }
  return hash;
}

/*
 * This should return a nonzero value if the two strings are identical 
 * (case sensitive comparison) and 0 otherwise.
 */
int stringEquals(void *s1, void *s2) {
  char *string1 = (char *)s1;
  char *string2 = (char *)s2;
  return strcmp(string1, string2) == 0;
}

/*
 * This function should read in every word from the dictionary and
 * store it in the hash table.  You should first open the file specified,
 * then read the words one at a time and insert them into the dictionary.
 * Once the file is read in completely, return.  You will need to allocate
 * (using malloc()) space for each word.  As described in the spec, you
 * can initially assume that no word is longer than 60 characters.  However,
 * for the final 20% of your grade, you cannot assumed that words have a bounded
 * length.  You CANNOT assume that the specified file exists.  If the file does
 * NOT exist, you should print some message to standard error and call exit(1)
 * to cleanly exit the program.
 *
 * Since the format is one word at a time, with new lines in between,
 * you can safely use fscanf() to read in the strings until you want to handle
 * arbitrarily long dictionary chacaters.
 */
void readDictionary1(char *dictName) {
  FILE *file = fopen(dictName, "r");
  if(file == NULL){
    fprintf(stderr, "Cannot open dictionary: %s\n", dictName);
    exit(1);
  }

  char buffer[61];
  while(fscanf(file, "%60s", buffer) == 1){
    char *word = malloc(strlen(buffer) + 1);
    if(word == NULL){
      fclose(file);
      exit(1);
    }

    strcpy(word, buffer);
    insertData(dictionary, word, word);
  }

  fclose(file);
}

void readDictionary(char *dictName){
  FILE *file = fopen(dictName, "r");
  if(file == NULL){
    fprintf(stderr, "Cannot open dictionary: %s\n", dictName);
    exit(1);
  }

  int c;
  int length = 0;
  int capicity = 64;
  char *word = malloc(capicity);

  while((c = fgetc(file)) != EOF){
    if(!isspace(c)){
      if(length + 1 >= capicity){
        int newCapicity = capicity * 2;
        char *newWord = realloc(word, newCapicity);

        if(newWord == NULL){
          free(word);
          exit(1);
        }

        word = newWord;
        capicity = newCapicity;
      }
      word[length++] = (char) c;
    }
    else{
      if(length > 0) {
        word[length] = '\0';
        char *wordStore = malloc(strlen(word) + 1);
        strcpy(wordStore, word);
        insertData(dictionary, wordStore, wordStore);
        length = 0;
      }
    }
  }

  if(length > 0){
    word[length] = '\0';
    char *wordStore = malloc(strlen(word) + 1);
    strcpy(wordStore, word);
    insertData(dictionary, wordStore, wordStore);
  }

  free(word);
  fclose(file);
}
/*
 * This should process standard input (stdin) and copy it to standard
 * output (stdout) as specified in the spec (e.g., if a standard 
 * dictionary was used and the string "this is a taest of  this-proGram" 
 * was given to stdin, the output to stdout should be 
 * "this is a teast [sic] of  this-proGram").  All words should be checked
 * against the dictionary as they are input, then with all but the first
 * letter converted to lowercase, and finally with all letters converted
 * to lowercase.  Only if all 3 cases are not in the dictionary should it
 * be reported as not found by appending " [sic]" after the error.
 *
 * Since we care about preserving whitespace and pass through all non alphabet
 * characters untouched, scanf() is probably insufficent (since it only considers
 * whitespace as breaking strings), meaning you will probably have
 * to get characters from stdin one at a time.
 *
 * Do note that even under the initial assumption that no word is longer than 60
 * characters, you may still encounter strings of non-alphabetic characters (e.g.,
 * numbers and punctuation) which are longer than 60 characters. Again, for the 
 * final 20% of your grade, you cannot assume words have a bounded length.
 */
void processInput1() {
  char word[61];
  int c;
  int length = 0;

  while((c = getchar()) != EOF){
    if(isalpha(c)){
      word[length++] = (char)c;
    }
    else{
      if(length > 0){
        word[length] = '\0';
        flushWord(word);
        length = 0;
      }

      putchar(c);
    }
  }

  if(length > 0){
    word[length] = '\0';
    flushWord(word);
    length = 0;
  }
}

void processInput(){
  int c;
  int length = 0;
  int capcity = 64;
  char *word = malloc(capcity);

  while((c = getchar()) != EOF){
    if(isalpha(c)){
      if(length + 1 >= capcity){
        int newCapicity = capcity * 2;
        char * newWord = realloc(word, newCapicity);

        if (newWord == NULL) {
          free(word);
          exit(1);
        }

        word = newWord;
        capcity = newCapicity;
      }
      word[length ++] = (char)c;
    }else{
      if(length > 0){
        word[length] = '\0';
        flushWord(word);
        length = 0;
      }
      putchar(c);
    }
  }

  if(length > 0){
    word[length] = '\0';
    flushWord(word);
    length = 0;
  }

  free(word);
}

void flushWord(char *word){
  fputs(word, stdout);

  if(findData(dictionary, word) != NULL){
    return;
  }

  char *wordCopy = malloc(strlen(word) + 1);
  if(wordCopy == NULL){
    exit(1);
  }
  strcpy(wordCopy, word);

  for(size_t i = 1; wordCopy[i] != '\0'; i++){
    wordCopy[i] = (char)tolower((unsigned char)wordCopy[i]);
  }

  if(findData(dictionary, wordCopy) != NULL){
    free(wordCopy);
    return;
  }
  
  wordCopy[0] = (char)tolower((unsigned char)wordCopy[0]);

  if(findData(dictionary, wordCopy) != NULL){
    free(wordCopy);
    return;
  }

  fputs(" [sic]", stdout);
  free(wordCopy);
}
