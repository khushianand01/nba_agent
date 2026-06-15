with open('src/static/index.html', encoding='utf-8') as f:
    content = f.read()

# Use LF-only marker (the file has \n, not \r\n)
marker = '                        </div>\n                    </div>\n\n                    <!-- Granular Agent Tabs -->'

agent_html = r"""                        </div>

                        <!-- Agent Extraction Output Cards -->
                        <div style="display:flex; flex-direction:column; gap:0.6rem;" id="agent-cards-section">
                            <h4 style="font-size:0.85rem; font-weight:700; color:var(--text-primary); text-transform:uppercase; letter-spacing:0.05em;">Agent Extraction Outputs</h4>
                            <div class="agent-cards-row">
                                <div class="agent-card">
                                    <div class="agent-card-header open" style="background:rgba(16,185,129,0.12);color:var(--accent-emerald);" onclick="toggleAgentCard(this)">
                                        <span>&#x1F4F1; WhatsApp</span><span class="chevron">&#x25B2;</span>
                                    </div>
                                    <div class="agent-card-body open">
                                        <div class="agent-row"><span class="agent-row-label">Claimed Amount</span><span class="agent-row-val" id="ag-wa-amount">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Payment Date</span><span class="agent-row-val" id="ag-wa-date">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Channel</span><span class="agent-row-val" id="ag-wa-channel">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Tone</span><span class="agent-row-val" id="ag-wa-tone">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Debt Acknowledged</span><span class="agent-row-val" id="ag-wa-ack">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Credibility Score</span><span class="agent-row-val" id="ag-wa-cred">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">PTP Date</span><span class="agent-row-val" id="ag-wa-ptp">-</span></div>
                                        <div class="agent-row" style="flex-direction:column;align-items:flex-start;gap:0.2rem;"><span class="agent-row-label">Analyst Note</span><span style="font-size:0.78rem;color:var(--text-secondary);line-height:1.5;" id="ag-wa-note">-</span></div>
                                        <div class="agent-row" style="flex-direction:column;align-items:flex-start;gap:0.2rem;"><span class="agent-row-label">Behavior Signals</span><span style="font-size:0.78rem;color:var(--accent-amber);line-height:1.5;" id="ag-wa-signals">-</span></div>
                                        <div class="agent-row" style="flex-direction:column;align-items:flex-start;gap:0.2rem;border-bottom:none;"><span class="agent-row-label">Key Statements</span><span style="font-size:0.78rem;color:var(--text-secondary);line-height:1.5;" id="ag-wa-statements">-</span></div>
                                    </div>
                                </div>
                                <div class="agent-card">
                                    <div class="agent-card-header open" style="background:rgba(168,85,247,0.12);color:var(--accent-purple);" onclick="toggleAgentCard(this)">
                                        <span>&#x1F4DE; Call Analyzer</span><span class="chevron">&#x25B2;</span>
                                    </div>
                                    <div class="agent-card-body open">
                                        <div class="agent-row"><span class="agent-row-label">Call Date</span><span class="agent-row-val" id="ag-call-date">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Disposition</span><span class="agent-row-val" id="ag-call-dispo">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Sentiment</span><span class="agent-row-val" id="ag-call-sentiment">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Sentiment Arc</span><span class="agent-row-val" id="ag-call-arc">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Verbal PTP Amount</span><span class="agent-row-val" id="ag-call-ptp-amount">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Verbal PTP Date</span><span class="agent-row-val" id="ag-call-ptp-date">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Commitment</span><span class="agent-row-val" id="ag-call-commit">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Contradicts Chat</span><span class="agent-row-val" id="ag-call-contra">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Escalation</span><span class="agent-row-val" id="ag-call-escalate">-</span></div>
                                        <div class="agent-row" style="flex-direction:column;align-items:flex-start;gap:0.2rem;"><span class="agent-row-label">Analyst Note</span><span style="font-size:0.78rem;color:var(--text-secondary);line-height:1.5;" id="ag-call-note">-</span></div>
                                        <div class="agent-row" style="flex-direction:column;align-items:flex-start;gap:0.2rem;border-bottom:none;"><span class="agent-row-label">Observations</span><span style="font-size:0.78rem;color:var(--text-secondary);line-height:1.5;" id="ag-call-obs">-</span></div>
                                    </div>
                                </div>
                                <div class="agent-card">
                                    <div class="agent-card-header open" style="background:rgba(245,158,11,0.12);color:var(--accent-amber);" onclick="toggleAgentCard(this)">
                                        <span>&#x1F9FE; OCR Receipt</span><span class="chevron">&#x25B2;</span>
                                    </div>
                                    <div class="agent-card-body open">
                                        <div class="agent-row"><span class="agent-row-label">Status</span><span class="agent-row-val" id="ag-ocr-status">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Extracted Amount</span><span class="agent-row-val" id="ag-ocr-amount">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Txn Date</span><span class="agent-row-val" id="ag-ocr-date">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Reference #</span><span class="agent-row-val" id="ag-ocr-ref">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Bank</span><span class="agent-row-val" id="ag-ocr-bank">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Sender</span><span class="agent-row-val" id="ag-ocr-sender">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">Receiver</span><span class="agent-row-val" id="ag-ocr-receiver">-</span></div>
                                        <div class="agent-row"><span class="agent-row-label">OCR Confidence</span><span class="agent-row-val" id="ag-ocr-conf">-</span></div>
                                        <div class="agent-row" style="flex-direction:column;align-items:flex-start;gap:0.2rem;border-bottom:none;"><span class="agent-row-label">Tampering Signals</span><span style="font-size:0.78rem;color:var(--accent-rose);line-height:1.5;" id="ag-ocr-tamper">None</span></div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Granular Agent Tabs -->"""

if marker in content:
    new_content = content.replace(marker, agent_html, 1)
    with open('src/static/index.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print('SUCCESS: Agent cards inserted')
else:
    print('MARKER NOT FOUND')
    idx = content.find('<!-- Granular Agent Tabs -->')
    print(repr(content[idx-250:idx]))
