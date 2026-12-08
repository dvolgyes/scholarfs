"""The fields that the mount requests from the Graph API."""

LISTED = "paperId,corpusId,externalIds,title,year,citationCount,openAccessPdf"
DETAIL = (
    f"{LISTED},abstract,venue,journal,publicationDate,publicationTypes,fieldsOfStudy,"
    "referenceCount,influentialCitationCount,isOpenAccess,citationStyles,authors"
)
EDGE = "contexts,intents,contextsWithIntent,isInfluential," + LISTED
AUTHOR = (
    "authorId,name,affiliations,homepage,paperCount,citationCount,hIndex,externalIds"
)
AUTHOR_HIT = "authorId,name,paperCount,citationCount"
