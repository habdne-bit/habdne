# TURAB — API Inventory (generated)

**Do not edit.** Regenerate with `db/gate/generate_api_inventory.py`.

- Source: `docs/api/openapi_effective_v0.2.3.yaml`
- Source SHA-256: `586af7284e48e0dafe3d0b3a7754b07b2ad079b659102a8be43514d1e9ad996f`
- Operations: 85 · role-annotated: 78 · unauthenticated: 6

## Unauthenticated operations

This is a closed list. Any addition is a security change, not a routine one
(RFC-001 R10.4).

| operationId | Method | Path |
|---|---|---|
| `getLocations` | GET | `/locations` |
| `getMasterCriterionDefinitions` | GET | `/master/criterion-definitions` |
| `getPublicProperties` | GET | `/public/properties` |
| `postAuthOtpStart` | POST | `/auth/otp/start` |
| `postAuthOtpVerify` | POST | `/auth/otp/verify` |
| `postWebhooksWhatsapp` | POST | `/webhooks/whatsapp` |

## Authenticated operations without declared roles

Each needs an explicit policy decision before implementation.

| operationId | Method | Path |
|---|---|---|
| `getReasonCodes` | GET | `/reason-codes` |

## All operations

| operationId | Method | Path | Roles | Object authorization |
|---|---|---|---|---|
| `attachPartyPhoneContactPoint` | POST | `/parties/{party_id}/contact-points/phone` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `getAudit` | GET | `/audit` | `ADMIN`, `REVIEWER` | — |
| `getBackofficePilotReport` | GET | `/backoffice/pilot-report` | `ADMIN` | ADMIN only. The read is recorded once, as a list, with no result. It writes nothing else. |
| `getBackofficeQueuesExternalLeads` | GET | `/backoffice/queues/external-leads` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal queue. Filters and sorting must be deterministic and role-aware. |
| `getBackofficeQueuesExternalLeadsPage` | GET | `/backoffice/queues/external-leads/page` | `ADMIN`, `OPERATOR`, `REVIEWER` | Staff-only, audited once per page. The operation for operational volume; its guarantee is Delta §3.4, exactly as stated there. |
| `getBackofficeQueuesMatches` | GET | `/backoffice/queues/matches` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal queue. Filters and sorting must be deterministic and role-aware. |
| `getBackofficeQueuesOpportunities` | GET | `/backoffice/queues/opportunities` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal queue. Filters and sorting must be deterministic and role-aware. |
| `getBackofficeQueuesProperties` | GET | `/backoffice/queues/properties` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal queue. Filters and sorting must be deterministic and role-aware. |
| `getBackofficeQueuesRequests` | GET | `/backoffice/queues/requests` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal queue. Filters and sorting must be deterministic and role-aware. |
| `getCommunicationThreadsThreadIdSummary` | GET | `/communication/threads/{thread_id}/summary` | `ADMIN`, `OPERATOR` | Staff-only, REVIEWER left out: a fact may be a price a seller expects in private. The read is recorded once. Refused 503 AI_ASSISTANCE_DISABLED while switched off. A thread_id that names nothing is refused 403 OBJECT_NOT_AUTHORIZED and recorded; never 404. A body is read only under an archive consent in force now, and never leaves the system. |
| `getExternalLeadsLeadIdCallBrief` | GET | `/external-leads/{lead_id}/call-brief` | `ADMIN`, `OPERATOR`, `REVIEWER` | Staff-only, audited read. Never carries raw text, a URL, the raw payload or a contact point's value. CONSENT_CURRENT is computed at the read and authorizes nothing (Delta §3.3). A lead_id that names no lead, or a lead the caller may not act on, is refused 403 OBJECT_NOT_AUTHORIZED and the denial recorded (RFC-001 R5.3b and section 10 stage 5; Delta section 3.0); never 404. |
| `getIdentityCandidates` | GET | `/identity/candidates` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `getLocations` | GET | `/locations` | — | — |
| `getMasterCriterionDefinitions` | GET | `/master/criterion-definitions` | — | — |
| `getMatchesMatchId` | GET | `/matches/{match_id}` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `getMatchesMatchIdNarrative` | GET | `/matches/{match_id}/narrative` | `ADMIN`, `OPERATOR`, `REVIEWER` | Staff-only; the read is recorded once. Refused 503 while switched off. Built from codes and labels; no value, amount, id, score or percentage in its lines. An unknown match_id is 403 OBJECT_NOT_AUTHORIZED. |
| `getMeOpportunitiesOpportunityId` | GET | `/me/opportunities/{opportunity_id}` | `CUSTOMER` | Opportunity request MUST belong to caller. Response renderer MUST enforce sharing_scope and never expose seller_expectation or internal claims. |
| `getMeParty` | GET | `/me/party` | `CUSTOMER` | Bound to authenticated account.party_id; no arbitrary party id accepted. |
| `getMePropertiesPropertyId` | GET | `/me/properties/{property_id}` | `CUSTOMER` | Caller must manage/own/claim this property; otherwise 404/403. Public browsing uses /public/properties. |
| `getMeRequestsRequestId` | GET | `/me/requests/{request_id}` | `CUSTOMER` | request.party_id MUST equal authenticated account.party_id or explicit delegated authorization. |
| `getObservationsObservationIdAiProposals` | GET | `/observations/{observation_id}/ai-proposals` | `ADMIN`, `OPERATOR` | Staff-only; the read is recorded once. Works while the assistance is switched off. An unknown observation_id is 403 OBJECT_NOT_AUTHORIZED. |
| `getOpportunitiesOpportunityId` | GET | `/opportunities/{opportunity_id}` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal resource access; role check plus business-purpose authorization. Customer access uses /me/* endpoints. |
| `getPartiesPartyId` | GET | `/parties/{party_id}` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal resource access; role check plus business-purpose authorization. Customer access uses /me/* endpoints. |
| `getPartiesPartyIdTimeline` | GET | `/parties/{party_id}/timeline` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `getPropertiesPropertyId` | GET | `/properties/{property_id}` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal resource access; role check plus business-purpose authorization. Customer access uses /me/* endpoints. |
| `getPropertiesPropertyIdAssistanceFlags` | GET | `/properties/{property_id}/assistance-flags` | `ADMIN`, `OPERATOR`, `REVIEWER` | Staff-only; the read is recorded once. Refused 503 while switched off. An alias answers as its canonical property. An unknown property_id is 403 OBJECT_NOT_AUTHORIZED. |
| `getPropertiesPropertyIdRelations` | GET | `/properties/{property_id}/relations` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `getPropertiesPropertyIdWillingnessStatements` | GET | `/properties/{property_id}/willingness-statements` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `getPublicProperties` | GET | `/public/properties` | — | — |
| `getReasonCodes` | GET | `/reason-codes` | — | — |
| `getRequestsRequestId` | GET | `/requests/{request_id}` | `ADMIN`, `OPERATOR`, `REVIEWER` | Internal resource access; role check plus business-purpose authorization. Customer access uses /me/* endpoints. |
| `getRequestsRequestIdAssistanceFlags` | GET | `/requests/{request_id}/assistance-flags` | `ADMIN`, `OPERATOR`, `REVIEWER` | Staff-only; the read is recorded once. Refused 503 while switched off. The request is never changed. An unknown request_id is 403 OBJECT_NOT_AUTHORIZED. |
| `getRequestsRequestIdDiagnostic` | GET | `/requests/{request_id}/diagnostic` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `getRequestsRequestIdDiscovery` | GET | `/requests/{request_id}/discovery` | `ADMIN`, `OPERATOR`, `REVIEWER` | Staff-only; the read is recorded once. Refused 503 AI_ASSISTANCE_DISABLED while switched off. A request_id that names nothing is refused 403 OBJECT_NOT_AUTHORIZED and recorded; never 404. Nothing is stored; no match is created. |
| `getTasks` | GET | `/tasks` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `patchOffersOfferId` | PATCH | `/offers/{offer_id}` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `patchPartiesPartyId` | PATCH | `/parties/{party_id}` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `patchPropertiesPropertyId` | PATCH | `/properties/{property_id}` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `patchRequestsRequestId` | PATCH | `/requests/{request_id}` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postAiProposalsProposalIdDecision` | POST | `/ai-proposals/{proposal_id}/decision` | `ADMIN`, `OPERATOR` | Staff-only and separation-sensitive (INV-2). An ATTRIBUTE approved or corrected writes one DECLARED claim; no other kind changes anything. Works while the assistance is switched off. An unknown proposal_id is 403 OBJECT_NOT_AUTHORIZED. |
| `postAuthOtpStart` | POST | `/auth/otp/start` | — | — |
| `postAuthOtpVerify` | POST | `/auth/otp/verify` | — | — |
| `postClaims` | POST | `/claims` | `ADMIN`, `OPERATOR` | — |
| `postClaimsClaimIdVerificationEvents` | POST | `/claims/{claim_id}/verification-events` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `postCommunicationThreads` | POST | `/communication/threads` | `ADMIN`, `OPERATOR` | — |
| `postCommunicationThreadsThreadIdMessages` | POST | `/communication/threads/{thread_id}/messages` | `ADMIN`, `OPERATOR` | — |
| `postConsentsBindings` | POST | `/consents/bindings` | `ADMIN`, `OPERATOR` | Server validates consent party, scope, status and resource-party consistency. |
| `postConsentsConsentIdRevoke` | POST | `/consents/{consent_id}/revoke` | `ADMIN`, `OPERATOR`, `CUSTOMER` | CUSTOMER may revoke only consent belonging to own party; staff require operational authority. |
| `postExternalLeads` | POST | `/external-leads` | `ADMIN`, `OPERATOR` | — |
| `postExternalLeadsLeadIdContactAttempts` | POST | `/external-leads/{lead_id}/contact-attempts` | `ADMIN`, `OPERATOR` | Staff-only. Records an attempt made outside TURAB; sends nothing. The lead's contact status is derived from the outcome (Delta §3.1). A lead_id that names no lead, or a lead the caller may not act on, is refused 403 OBJECT_NOT_AUTHORIZED and the denial recorded (RFC-001 R5.3b and section 10 stage 5; Delta section 3.0); never 404. |
| `postExternalLeadsLeadIdConvert` | POST | `/external-leads/{lead_id}/convert` | `ADMIN`, `OPERATOR` | — |
| `postExternalLeadsLeadIdStatus` | POST | `/external-leads/{lead_id}/status` | `ADMIN`, `OPERATOR` | Staff-only. CONSENTED re-checks the grant under a FOR SHARE lock (Delta §3.2); CONVERTED is never set here. A lead_id that names no lead, or a lead the caller may not act on, is refused 403 OBJECT_NOT_AUTHORIZED and the denial recorded (RFC-001 R5.3b and section 10 stage 5; Delta section 3.0); never 404. |
| `postIdentityCandidatesCandidateIdReview` | POST | `/identity/candidates/{candidate_id}/review` | `ADMIN`, `REVIEWER` | — |
| `postIdentityCandidatesGenerate` | POST | `/identity/candidates/generate` | `ADMIN`, `OPERATOR` | — |
| `postInterests` | POST | `/interests` | `CUSTOMER`, `ADMIN`, `OPERATOR` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postInterestsInterestIdConvertToRequest` | POST | `/interests/{interest_id}/convert-to-request` | `CUSTOMER`, `ADMIN`, `OPERATOR` | A CUSTOMER converts their own party's interest only; another's is concealed as one that does not exist. Staff need the party's current ASSISTED_ENTRY consent. |
| `postMatchesMatchIdReview` | POST | `/matches/{match_id}/review` | `ADMIN`, `REVIEWER` | — |
| `postObservations` | POST | `/observations` | `ADMIN`, `OPERATOR` | — |
| `postObservationsObservationIdAiProposals` | POST | `/observations/{observation_id}/ai-proposals` | `ADMIN`, `OPERATOR` | Staff-only and separation-sensitive (INV-2). Refused 503 AI_ASSISTANCE_DISABLED while the assistance is switched off. An observation_id or property_id that names nothing is refused 403 OBJECT_NOT_AUTHORIZED and recorded; never 404. Changes no property, offer, request, claim or opportunity. |
| `postOffersOfferIdReconfirm` | POST | `/offers/{offer_id}/reconfirm` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may reconfirm only own offer; server records provenance and updates offer freshness transactionally. |
| `postOffersOfferIdSources` | POST | `/offers/{offer_id}/sources` | `ADMIN`, `OPERATOR` | — |
| `postOffersOfferIdState` | POST | `/offers/{offer_id}/state` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may mutate only own offer. State machine validation required. |
| `postOpportunitiesOpportunityIdClose` | POST | `/opportunities/{opportunity_id}/close` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `postOpportunitiesOpportunityIdResponses` | POST | `/opportunities/{opportunity_id}/responses` | `CUSTOMER`, `ADMIN`, `OPERATOR` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postOpportunitiesOpportunityIdRevalidate` | POST | `/opportunities/{opportunity_id}/revalidate` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `postOpportunitiesOpportunityIdShare` | POST | `/opportunities/{opportunity_id}/share` | `ADMIN`, `OPERATOR` | — |
| `postParties` | POST | `/parties` | `ADMIN`, `OPERATOR` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postPartiesPartyIdConsents` | POST | `/parties/{party_id}/consents` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postProperties` | POST | `/properties` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postPropertiesPropertyIdImages` | POST | `/properties/{property_id}/images` | `ADMIN`, `OPERATOR` | Staff-only and separation-sensitive (INV-2). Works while the AI assistance is switched off. A property_id that names nothing is refused 403 OBJECT_NOT_AUTHORIZED and recorded; never 404. |
| `postPropertiesPropertyIdOffers` | POST | `/properties/{property_id}/offers` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postPropertiesPropertyIdReconfirm` | POST | `/properties/{property_id}/reconfirm` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postPropertiesPropertyIdRelations` | POST | `/properties/{property_id}/relations` | `ADMIN`, `OPERATOR` | Staff-only. The server validates that the party and the property both exist. Creating a relation grants the party's accounts no authority over the property or its offers, and the server must not treat it as an authorization input (RFC-001 R4.5, R4.12). |
| `postPropertiesPropertyIdWillingnessStatements` | POST | `/properties/{property_id}/willingness-statements` | `ADMIN`, `OPERATOR` | Staff-only. The party must have a relation to the property in force. A statement grants no authority and is no consent. |
| `postPropertyRelationEnd` | POST | `/properties/{property_id}/relations/{relation_id}/end` | `ADMIN`, `OPERATOR` | — |
| `postRecordsClaim` | POST | `/records/claim` | `CUSTOMER`, `ADMIN`, `OPERATOR` | For customer, verified contact point and resource party relationship are mandatory. Command changes ASSISTED/UNCLAIMED to SHARED_MANAGEMENT/CLAIMED transactionally; no duplicate resource is created. |
| `postRequests` | POST | `/requests` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postRequestsRequestIdCriteria` | POST | `/requests/{request_id}/criteria` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postRequestsRequestIdMarketStatement` | POST | `/requests/{request_id}/market-statement` | `ADMIN`, `OPERATOR` | Staff-only. The answers are indicative, and decide nothing. |
| `postRequestsRequestIdMatchingRun` | POST | `/requests/{request_id}/matching/run` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `postRequestsRequestIdReconfirm` | POST | `/requests/{request_id}/reconfirm` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postRequestsRequestIdState` | POST | `/requests/{request_id}/state` | `ADMIN`, `OPERATOR`, `CUSTOMER` | Customer may act only on resources owned/managed by authenticated party; service MUST enforce object-level authorization in addition to role. |
| `postResolutions` | POST | `/resolutions` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `postTasksTaskIdComplete` | POST | `/tasks/{task_id}/complete` | `ADMIN`, `OPERATOR`, `REVIEWER` | — |
| `postWebhooksWhatsapp` | POST | `/webhooks/whatsapp` | — | — |
