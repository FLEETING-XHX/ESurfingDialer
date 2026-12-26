#include <libxml/parser.h>
#include <stdio.h>
int main(void) {
 const xmlFeature required[]={XML_WITH_THREAD,XML_WITH_TREE,XML_WITH_OUTPUT,XML_WITH_ICONV};
 const xmlFeature removed[]={XML_WITH_HTML,XML_WITH_XPATH,XML_WITH_SCHEMAS,XML_WITH_SCHEMATRON,XML_WITH_READER,XML_WITH_WRITER,XML_WITH_XINCLUDE,XML_WITH_XPTR,XML_WITH_C14N,XML_WITH_REGEXP,XML_WITH_VALID,XML_WITH_CATALOG,XML_WITH_DEBUG,XML_WITH_ZLIB};
 for(unsigned i=0;i<sizeof(required)/sizeof(*required);++i)if(!xmlHasFeature(required[i]))return 1;
 for(unsigned i=0;i<sizeof(removed)/sizeof(*removed);++i)if(xmlHasFeature(removed[i]))return 2;
 puts("private XML runtime: required features enabled, unused features disabled");
 return 0;
}
