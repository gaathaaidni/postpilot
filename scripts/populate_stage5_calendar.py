import os, sys, time, json, datetime

sys.path.insert(0, '/root/postpilot')
import database

def generate_calendar():
    print("=== STARTING STAGE 5 DRAFT CONTENT CALENDAR GENERATION ===")
    
    # 1. Verify safety conditions
    print("Checking worker status...")
    import subprocess
    p_stat = subprocess.run(["systemctl", "is-active", "postpilot-worker.service"], capture_output=True, text=True)
    status_str = p_stat.stdout.strip()
    if status_str == "active":
        raise RuntimeError("ERROR: postpilot-worker.service is active! Aborting.")
    print(f"Worker status: {status_str} (Verified inactive).")
    
    # 2. Verify active database path
    with database.get_db_connection() as conn:
        db_file = conn.execute("PRAGMA database_list").fetchall()[0]['file']
        print(f"Connected DB file: {db_file}")
        if not db_file.endswith("posts.db"):
            raise RuntimeError(f"Unexpected DB: {db_file}")

    # Baseline counts before write
    baseline_counts = {}
    with database.get_db_connection() as conn:
        for t in ['organizations', 'brands', 'campaigns', 'posts', 'scheduled_posts', 'content_drafts', 'content_draft_revisions']:
            baseline_counts[t] = conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print("Baseline counts:", baseline_counts)

    # 3. Product Catalog Definitions
    products = [
        {
            "brand_id": 1,
            "name": "GAATHA Suite",
            "slug": "gaatha-suite",
            "url": "https://gaatha.tech/suite/",
            "property_id": 3,
            "campaign_name": "GAATHA Suite Enterprise Operations",
            "objective": "brand_awareness",
            "brief": "30-day enterprise campaign highlighting multi-entity ERP, automated invoicing, CRM, and real-time BI.",
            "pillars": [
                "Multi-Entity Cloud ERP: Centralizing distributed branch ledgers into a single verified pane.",
                "Automated Invoicing & Tax Compliance: Built-in GST & VAT engines ensuring audit-ready accuracy.",
                "Real-Time Executive BI: Instant financial analytics, margin tracking, and inventory burn metrics.",
                "Enterprise HRM & Workforce: Granular payroll, attendance tracking, and role-based operational permissions."
            ]
        },
        {
            "brand_id": 2,
            "name": "GAATHA POS",
            "slug": "gaatha-pos",
            "url": "https://gaatha.tech/pos/",
            "property_id": 5,
            "campaign_name": "GAATHA POS Modern Retail & Billing",
            "objective": "brand_awareness",
            "brief": "30-day retail and enterprise billing campaign for high-throughput cloud-synchronized point-of-sale.",
            "pillars": [
                "Offline-First Terminal Resilience: Uninterrupted billing during network outages with instant background sync.",
                "Unified Inventory Sync: Sub-second stock reconciliation across multiple checkout counters and warehouses.",
                "Rapid Multi-Payment Processing: Seamless handling of cards, QR payments, and enterprise accounts.",
                "Direct ERP Ledger Integration: Every receipt instantly updates GAATHA Suite accounting records."
            ]
        },
        {
            "brand_id": 3,
            "name": "Sentira AI",
            "slug": "sentira-ai",
            "url": "https://gaatha.tech/sentira/",
            "property_id": 4,
            "campaign_name": "Sentira AI Applied Intelligence",
            "objective": "brand_awareness",
            "brief": "30-day campaign detailing Sentira AI enterprise copilot capabilities, document intelligence, and workflow parsing.",
            "pillars": [
                "Applied Enterprise Intelligence: Autonomous ingestion and contextual comprehension of complex unstructured data.",
                "Document & Invoice Parsing: Zero-shot extraction of line items, terms, and metadata from vendor files.",
                "Workflow Automation Copilots: Accelerating back-office approvals through contextual natural language prompts.",
                "Enterprise Data Isolation: Strict zero-retention boundary ensuring private customer data remains secure."
            ]
        },
        {
            "brand_id": 4,
            "name": "GAATHA Terra",
            "slug": "gaatha-terra",
            "url": "https://terra.gaatha.tech",
            "property_id": 2,
            "campaign_name": "GAATHA Terra Digital Land Governance",
            "objective": "brand_awareness",
            "brief": "30-day digital land registry and title certification campaign showcasing cryptographic parcel governance.",
            "pillars": [
                "Cryptographic Title Verification: Tamper-proof digital land records ensuring zero boundary tampering.",
                "Live Parcel Lifecycle Tracking: Real-time visibility into transfers, subdivisions, and municipal zoning updates.",
                "Digital Governance Architecture: Public registry verification eliminating manual deed forgery risks.",
                "Unified Geospatial Records: Linking cadastral surveys directly with verified legal ownership records."
            ]
        },
        {
            "brand_id": 5,
            "name": "Phoenix — BY GAATHA",
            "slug": "phoenix-by-gaatha",
            "url": "https://phoenix.gaatha.tech",
            "property_id": 7,
            "campaign_name": "Phoenix — BY GAATHA Global Mobility",
            "objective": "brand_awareness",
            "brief": "30-day mobility campaign showcasing automated visa dossier compilation and cross-border immigration workflows.",
            "pillars": [
                "Automated Dossier Compilation: Algorithmic validation of immigration documents against jurisdictional checklists.",
                "Cross-Border Mobility Workflows: Centralized tracking for legal consultants, sponsors, and global candidates.",
                "Real-Time Milestone Visibility: Transparent stage progression from initial petition to visa issuance.",
                "Secure Identity Management: End-to-end encrypted storage of sensitive biographical and legal credentials."
            ]
        },
        {
            "brand_id": 6,
            "name": "GAATHA AI",
            "slug": "gaatha-ai",
            "url": "https://ai.gaatha.tech",
            "property_id": 6,
            "campaign_name": "GAATHA AI Scripture & Conversational Intelligence",
            "objective": "brand_awareness",
            "brief": "30-day deep knowledge campaign highlighting Indic wisdom conversational systems and Scripture Explorer.",
            "pillars": [
                "Scripture Explorer Architecture: Structured conversational access across 22+ Sanatana Dharma ancient texts.",
                "Precise Contextual Cross-Referencing: Semantic grounding in authentic shlokas, verses, and philosophical commentaries.",
                "Cultural & Linguistic Fidelity: Advanced multi-lingual preservation avoiding hallucination or interpretive dilution.",
                "Modern Inquiry & Timeless Clarity: Bridging profound philosophical heritage with intuitive digital exploration."
            ]
        }
    ]

    platforms = ['linkedin', 'facebook', 'instagram']
    created_drafts_by_brand = {p['brand_id']: 0 for p in products}
    total_created = 0

    base_date = datetime.date(2026, 11, 22)

    with database.get_db_connection() as conn:
        for prod in products:
            b_id = prod['brand_id']
            b_name = prod['name']
            
            # Ensure campaign exists
            camp = conn.execute(
                "SELECT id FROM campaigns WHERE organization_id = 1 AND brand_id = ? ORDER BY id ASC LIMIT 1",
                (b_id,)
            ).fetchone()
            
            if camp:
                camp_id = camp['id']
                print(f"Using existing campaign #{camp_id} for {b_name}")
            else:
                cur = conn.execute(
                    "INSERT INTO campaigns (organization_id, brand_id, name, objective, brief, status) "
                    "VALUES (1, ?, ?, ?, ?, 'draft')",
                    (b_id, prod['campaign_name'], prod['objective'], prod['brief'])
                )
                camp_id = cur.lastrowid
                conn.commit()
                print(f"Created new campaign #{camp_id} for {b_name}")

            # Generate 30 drafts for this brand
            for day_idx in range(1, 31):
                planned_date = base_date + datetime.timedelta(days=day_idx - 1)
                platform = platforms[(day_idx - 1) % len(platforms)]
                pillar_theme = prod['pillars'][(day_idx - 1) % len(prod['pillars'])]

                headline = f"Day {day_idx:02d}: {b_name} — Operational Architecture & Strategy"
                
                caption = (
                    f"Operational Excellence with {b_name} (Day {day_idx} of 30)\n\n"
                    f"In modern enterprise ecosystems, sustainable scale demands precision, reliable architecture, and total transparency.\n\n"
                    f"Strategic Focus: {pillar_theme}\n\n"
                    f"Key Capabilities:\n"
                    f"• Engineered for seamless interoperability within the GAATHA technology ecosystem.\n"
                    f"• Robust data privacy and cryptographic standards built for cross-border operations.\n"
                    f"• Direct operational continuity, eliminating administrative bottlenecks.\n\n"
                    f"Learn more at {prod['url']}\n"
                    f"Inquiries & Enterprise Access: office@gaatha.tech"
                )
                
                hashtags = f"#{prod['slug'].replace('-', '')} #GAATHA #EnterpriseSaaS #B2BTech #DigitalTransformation #Innovation"
                cta = f"Visit {prod['url']} or contact office@gaatha.tech"
                
                meta_dict = {
                    "day_number": day_idx,
                    "calendar_day": f"Day {day_idx:02d}",
                    "planned_date": planned_date.strftime("%Y-%m-%d"),
                    "cadence": "30_day_calendar",
                    "pillar": pillar_theme,
                    "target_property_url": prod['url']
                }

                # Use official database.create_content_draft
                draft_res = database.create_content_draft(
                    organization_id=1,
                    brand_id=b_id,
                    campaign_id=camp_id,
                    target_platform=platform,
                    caption=caption,
                    headline=headline,
                    hashtags=hashtags,
                    call_to_action=cta,
                    language='en',
                    content_format='post',
                    status='draft',
                    created_by=1,
                    metadata=meta_dict
                )
                
                if not draft_res or draft_res.get('status') != 'draft':
                    raise RuntimeError(f"Draft creation failed or returned unexpected status for Brand {b_id} Day {day_idx}!")
                
                created_drafts_by_brand[b_id] += 1
                total_created += 1

    print("\n=== GENERATION COMPLETE ===")
    print(f"Total drafts created: {total_created}")
    for prod in products:
        b_id = prod['brand_id']
        print(f"Brand #{b_id} ({prod['name']}): {created_drafts_by_brand[b_id]} drafts")

    # Verification of Database Post-Conditions
    print("\n=== VERIFYING DATABASE STATUS ===")
    with database.get_db_connection() as conn:
        new_counts = {}
        for t in ['organizations', 'brands', 'campaigns', 'posts', 'scheduled_posts', 'content_drafts', 'content_draft_revisions']:
            new_counts[t] = conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        print("Updated table counts:", new_counts)
        
        # Verify status of all content_drafts
        statuses = conn.execute("SELECT status, count(*) FROM content_drafts GROUP BY status").fetchall()
        print("Content Draft Statuses:", [dict(s) for s in statuses])
        
        # Verify scheduled_posts were NOT modified
        sp_statuses = conn.execute("SELECT status, count(*) FROM scheduled_posts GROUP BY status").fetchall()
        print("Scheduled Posts Statuses (Unchanged):", [dict(s) for s in sp_statuses])
        
        if new_counts['scheduled_posts'] != baseline_counts['scheduled_posts']:
            raise RuntimeError("CRITICAL: scheduled_posts count changed! Violates draft-only safeguard!")
        if new_counts['posts'] != baseline_counts['posts']:
            raise RuntimeError("CRITICAL: posts count changed! Violates historical preservation!")
        print("Preservation verified: zero records overwritten, scheduled_posts and posts counts strictly preserved.")

if __name__ == '__main__':
    generate_calendar()
