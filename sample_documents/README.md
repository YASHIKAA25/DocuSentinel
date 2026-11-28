# DocuSentinel test documents

Both Word files are fictional sample data created for local testing. They contain no real company or customer information.

## Upload and try the analyst

1. Open the app at `http://localhost:3001` and sign in.
2. In **Documents**, upload both `.docx` files. Choose **Contract** for the Master SaaS Agreement and **Policy** for the Third-Party Security Policy.
3. Wait until each document shows **Ready**.
4. Open **AI Analyst** and ask one of the questions below. Check that the answer cites the relevant document and section.

## Suggested questions

- Compare the vendor's security incident notice deadline in the agreement with Acme's internal policy. Who must be notified, and when?
- Compare the contractual disaster recovery targets with Acme's minimum policy targets. State the RTO and RPO in each document.
- How long does the agreement allow for active-data deletion and backup expiry? How does that compare with the policy?
- What approval does the agreement require before adding a subprocessor, and what does Acme's policy require?
- What is the service availability target, how is it measured, and what service credits are available?
- When can Acme audit the provider, and how much notice is normally required?

The documents intentionally contain differences. The analyst should describe them as a comparison between the fictional documents, not decide which term legally controls.
