# Security

AgentProof 0.1 is a local prototype and does not perform authenticated source verification or production remediation. Do not deploy it as an authorization boundary.

Please report vulnerabilities privately using the repository's GitHub security advisory reporting mechanism when available; otherwise, request a private contact channel without posting exploit details or customer data publicly. Include a synthetic reproduction and relevant version.

Source adapters must authenticate events, enforce tenant binding and verify provenance. Never automatically retry uncertain transactions or trust free-form conversation text for authorization.
