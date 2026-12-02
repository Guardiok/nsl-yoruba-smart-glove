#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

// Exact user-confirmed assignments and selected expression drafts. Native review pending.
namespace glove {
enum class TokenKind {Letter,Expression,Space};
struct Token {const char* label;const char* text;uint16_t track;TokenKind kind;};
static const Token Codebook[36]={
 {"a","A",1,TokenKind::Letter},
 {"b","B",2,TokenKind::Letter},
 {"c","Ẹ",5,TokenKind::Letter},
 {"d","D",3,TokenKind::Letter},
 {"e","E",4,TokenKind::Letter},
 {"f","F",6,TokenKind::Letter},
 {"g","G",7,TokenKind::Letter},
 {"good","Ó dára",26,TokenKind::Expression},
 {"goodbye","Ó dàbọ̀",27,TokenKind::Expression},
 {"h","H",9,TokenKind::Letter},
 {"hello","Báwo ni?",28,TokenKind::Expression},
 {"hungry","Ebi ń pa mí",29,TokenKind::Expression},
 {"i","I",10,TokenKind::Letter},
 {"j","J",11,TokenKind::Letter},
 {"k","K",12,TokenKind::Letter},
 {"l","L",13,TokenKind::Letter},
 {"m","M",14,TokenKind::Letter},
 {"me","Èmi",30,TokenKind::Expression},
 {"n","N",15,TokenKind::Letter},
 {"no","Rárá",31,TokenKind::Expression},
 {"o","O",16,TokenKind::Letter},
 {"p","P",18,TokenKind::Letter},
 {"please","Ẹ jọ̀wọ́",32,TokenKind::Expression},
 {"q","Gb",8,TokenKind::Letter},
 {"r","R",19,TokenKind::Letter},
 {"s","S",20,TokenKind::Letter},
 {"sorry","Ẹ má bínú",33,TokenKind::Expression},
 {"t","T",22,TokenKind::Letter},
 {"u","U",23,TokenKind::Letter},
 {"v"," ",0,TokenKind::Space},
 {"w","W",24,TokenKind::Letter},
 {"x","Ọ",17,TokenKind::Letter},
 {"y","Y",25,TokenKind::Letter},
 {"yes","Bẹ́ẹ̀ ni",34,TokenKind::Expression},
 {"you","Ìwọ",35,TokenKind::Expression},
 {"z","Ṣ",21,TokenKind::Letter},
};
inline int tokenIndex(const char* label){if(!label)return -1;for(int i=0;i<36;++i)if(strcmp(label,Codebook[i].label)==0)return i;return -1;}
}

