#!/usr/bin/env python3
"""
RAVEN-AI — Local Intelligence Analysis Module
Phase 2: Runs ~1.5B parameter model locally via MLX on Apple Silicon
Analyzes BLACK RAVEN OSINT findings and produces strategic intelligence
"""

import json
import os
import re
import sys
import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    from mlx_lm.sample_utils import make_sampler
    MLX_AVAILABLE = True
except ImportError:
    MLX_AVAILABLE = False
    print("[!] MLX not installed. Run: pip install mlx mlx-lm")

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    COLOR = True
except ImportError:
    COLOR = False
    class Fore: RED = GREEN = YELLOW = BLUE = CYAN = MAGENTA = WHITE = RESET = ''
    class Style: BRIGHT = DIM = NORMAL = ''

VERSION = "1.0.0"
MODEL_PATH = os.path.expanduser("~/Projects/blackraven/models/raven-ai")

BANNER_AI = f"""
{Fore.RED}╔══════════════════════════════════════════════════════════════════════════════════╗
{Fore.RED}║{Fore.MAGENTA}{Style.BRIGHT}                    RAVEN-AI — Neural Intelligence Engine                  {Fore.RED}║
{Fore.RED}║{Fore.MAGENTA}              Local Inference | Apple Silicon Optimized | No Cloud              {Fore.RED}║
{Fore.RED}╠══════════════════════════════════════════════════════════════════════════════════╣
{Fore.RED}║{Fore.CYAN}  Model: Qwen2.5-1.5B-Instruct (MLX 4-bit)     Status: Local Only            {Fore.RED}║
{Fore.RED}╚══════════════════════════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""


class RavenAI:
    """Local AI analysis engine for OSINT findings."""
    
    def __init__(self, model_path: str = MODEL_PATH, verbose: bool = False):
        self.model_path = os.path.abspath(os.path.expanduser(model_path))
        self.verbose = verbose
        self.model = None
        self.tokenizer = None
        self._load_model()
    
    def _load_model(self):
        """Load the local MLX model."""
        if not MLX_AVAILABLE:
            print(f"{Fore.RED}[!] MLX not available. Install with: pip install mlx mlx-lm{Style.RESET_ALL}")
            return
        
        if not os.path.exists(self.model_path):
            print(f"{Fore.YELLOW}[!] Model not found at: {self.model_path}{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}[!] Run the download command from Phase 2 Block 2{Style.RESET_ALL}")
            return
        
        print(f"{Fore.CYAN}[+] Loading model: {self.model_path}{Style.RESET_ALL}")
        try:
            self.model, self.tokenizer = load(self.model_path)
            print(f"{Fore.GREEN}[+] Model loaded successfully{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[!] Failed to load model: {e}{Style.RESET_ALL}")
    
    def _generate(self, prompt: str, system_prompt: Optional[str] = None, 
                  max_tokens: int = 1024, temperature: float = 0.0) -> str:
        """Generate text from the local model."""
        if self.model is None:
            return "[ERROR] Model not loaded"
        
        # Format with chat template
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        formatted = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        
        try:
            sampler = make_sampler(temp=temperature, top_p=0.9)
            response = generate(
                self.model, self.tokenizer,
                prompt=formatted,
                max_tokens=max_tokens,
                sampler=sampler,
                verbose=False
            )
            return response.strip()
        except Exception as e:
            return f"[ERROR] Generation failed: {e}"
    
    def analyze_findings(self, findings: List[Dict]) -> Dict[str, Any]:
        """Analyze OSINT findings and produce intelligence summary."""
        if not findings:
            return {"error": "No findings to analyze"}
        
        # Summarize findings for the model
        finding_summary = []
        for i, f in enumerate(findings[:30]):  # Limit to 30 findings
            category = f.get("category", "?")
            source = f.get("source", "?")
            field = f.get("field", "?")
            value = f.get("value", "?")

            if category == "dork":
                finding_summary.append(
                    f"{i+1}. [SEARCH QUERY ONLY - NOT EVIDENCE] {source} | {field}: {value}"
                )
            else:
                finding_summary.append(
                    f"{i+1}. [{category.upper()}] {source} | {field}: {value}"
                )
        
        findings_text = "\n".join(finding_summary)
        
        system_prompt = """You are RAVEN-AI, an intelligence analysis AI integrated with the BLACK RAVEN OSINT toolkit. 
Your role is to analyze open-source intelligence findings and produce:
1. A summary of what was discovered
2. Key patterns and connections between data points
3. Risk indicators (credential leaks, suspicious activity)
4. Recommendations for further investigation

Be concise, analytical, and factual.
Do not invent data not present in the findings.
Do not claim a breach, leak, exposure, risk, or suspicious activity unless the provided finding explicitly supports it.
If evidence is weak, say "insufficient evidence".
Separate confirmed observations from hypotheses."""

        prompt = f"""Analyze these OSINT findings.

FINDINGS:
{findings_text}

Return the analysis in exactly this format:

SUMMARY:
A short, cautious overview of what the findings show. Do not mention leaks, breaches, credential exposure, or unauthorized access unless directly proven.

CONFIRMED OBSERVATIONS:
Bullet points based only on the provided findings.
Each bullet must include:
- Confidence: High, Medium, or Low
- Evidence: finding numbers that directly support the statement
Each bullet must include:
- Confidence: High, Medium, or Low
- Evidence: finding numbers that directly support the statement

POSSIBLE LEADS:
Items that may be worth manually reviewing. Use cautious language. Do not imply wrongdoing.
Each lead must include:
- Confidence: Medium or Low
- Evidence: finding numbers that make it worth reviewing
Each lead must include:
- Confidence: Medium or Low
- Evidence: finding numbers that make it worth reviewing

RISK INDICATORS:
Only list risks directly proven by the findings.
For username-only findings, always write: No confirmed risk indicators.
If a risk is listed, it must include:
- Confidence: High, Medium, or Low
- Evidence: finding numbers that directly prove the risk

RECOMMENDED NEXT STEPS:
Practical verification steps. Do not assume wrongdoing, leaks, breaches, or credential exposure."""

        result = self._generate(prompt, system_prompt=system_prompt, max_tokens=1500)
        
        return {
            "analysis": result,
            "findings_analyzed": len(findings),
            "timestamp": datetime.datetime.utcnow().isoformat(),
        }
    
    def generate_report_summary(self, report_data: Dict) -> str:
        """Generate a natural language summary of an entire report."""
        target = report_data.get("target", {})
        findings = report_data.get("findings", [])
        summary_stats = report_data.get("summary", {})
        
        target_info = f"Target: {target.get('name') or target.get('first_name','') + ' ' + target.get('last_name','')}"
        stats = f"Total: {report_data.get('total_findings', 0)} findings | Categories: {', '.join(summary_stats.keys())}"
        
        system_prompt = "You are an intelligence briefing writer. Summarize investigation findings concisely and professionally."
        prompt = f"""Write a one-paragraph intelligence briefing based on:

{target_info}
{stats}

Briefing:"""

        return self._generate(prompt, system_prompt=system_prompt, max_tokens=300, temperature=0.5)
    
    def extract_patterns(self, findings: List[Dict]) -> str:
        """Identify patterns and correlations in findings."""
        findings_text = json.dumps(findings[:20], indent=2)
        
        system_prompt = "You are a pattern recognition AI. Identify connections and correlations in intelligence data."
        prompt = f"""Identify patterns, connections, and anomalies in this OSINT data:

{findings_text}

Focus on:
- Same username across multiple platforms
- Email-to-username links
- Geographic patterns
- Breach correlations
- Any conflicting information"""

        return self._generate(prompt, system_prompt=system_prompt, max_tokens=800)


def analyze_json_report(json_path: str):
    """Load a BLACK RAVEN JSON report and analyze it with AI."""
    if not os.path.exists(json_path):
        print(f"{Fore.RED}[!] Report not found: {json_path}{Style.RESET_ALL}")
        return
    
    with open(json_path, 'r') as f:
        report = json.load(f)
    
    print(BANNER_AI)
    print(f"{Fore.CYAN}[+] Loading report: {json_path}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}[+] Findings to analyze: {report.get('total_findings', 0)}{Style.RESET_ALL}")
    
    ai = RavenAI(verbose=True)
    
    if ai.model is None:
        return
    
    print(f"\n{Fore.RED}{'═' * 60}{Style.RESET_ALL}")
    print(f"{Fore.RED}{Style.BRIGHT}  INTELLIGENCE ANALYSIS{Style.RESET_ALL}")
    print(f"{Fore.RED}{'═' * 60}{Style.RESET_ALL}")
    
    # Generate analysis
    result = ai.analyze_findings(report.get("findings", []))
    
    if "analysis" not in result:
        print(f"{Fore.YELLOW}[!] No analysis generated: {result.get('error', 'unknown error')}{Style.RESET_ALL}")
        return

    print(f"\n{Fore.WHITE}{result['analysis']}{Style.RESET_ALL}")
    print(f"\n{Fore.RED}{'═' * 60}{Style.RESET_ALL}")
    
    # Save AI analysis alongside the report
    report_dir = os.path.dirname(json_path)
    report_name = os.path.splitext(os.path.basename(json_path))[0]
    ai_output_path = os.path.join(report_dir, f"{report_name}_ai_analysis.json")
    
    with open(ai_output_path, 'w') as f:
        json.dump({
            "source_report": json_path,
            "analysis": result['analysis'],
            "findings_analyzed": result['findings_analyzed'],
            "timestamp": result['timestamp'],
        }, f, indent=2)
    
    print(f"{Fore.GREEN}[+] AI analysis saved to: {ai_output_path}{Style.RESET_ALL}")


def analyze_latest_report():
    """Find and analyze the most recent BLACK RAVEN JSON report."""
    output_dir = os.path.expanduser("~/Projects/blackraven/output")
    json_files = sorted(
        p for p in Path(output_dir).glob("blackraven_report_*.json")
        if not p.name.endswith("_ai_analysis.json")
    )
    
    if not json_files:
        print(f"{Fore.RED}[!] No BLACK RAVEN reports found in {output_dir}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[!] Run BLACK RAVEN first:{Style.RESET_ALL}")
        print(f"  python blackraven.py --username testuser --module username_recon")
        return
    
    latest = str(json_files[-1])
    print(f"{Fore.CYAN}[+] Latest report: {latest}{Style.RESET_ALL}")
    analyze_json_report(latest)


def interactive_analysis():
    """Interactive AI analysis of OSINT findings."""
    print(BANNER_AI)
    ai = RavenAI()
    
    if ai.model is None:
        return
    
    print(f"\n{Fore.CYAN}RAVEN-AI Interactive Mode{Style.RESET_ALL}")
    print(f"Paste OSINT findings (JSON) or type 'load <file>' to load a report")
    print(f"Type 'quit' to exit\n")
    
    while True:
        try:
            cmd = input(f"{Fore.RED}raven-ai>{Style.RESET_ALL} ").strip()
            
            if cmd.lower() in ('quit', 'exit', 'q'):
                break
            
            if cmd.lower().startswith('load '):
                path = cmd[5:].strip()
                analyze_json_report(os.path.expanduser(path))
                continue
            
            if cmd.lower() == 'latest':
                analyze_latest_report()
                continue
            
            if cmd:
                # Treat as a direct question to the AI
                response = ai._generate(cmd, max_tokens=500)
                print(f"\n{Fore.WHITE}{response}{Style.RESET_ALL}\n")
                
        except KeyboardInterrupt:
            print("\n")
            break
        except Exception as e:
            print(f"{Fore.RED}[!] Error: {e}{Style.RESET_ALL}")


def write_final_report(json_path: str):
    """Create one final Markdown report from Phase 1 findings + Phase 2 AI analysis."""
    if not os.path.exists(json_path):
        print(f"{Fore.RED}[!] Report not found: {json_path}{Style.RESET_ALL}")
        return

    with open(json_path, "r") as f:
        report = json.load(f)

    ai = RavenAI(verbose=True)
    if ai.model is None:
        return

    findings = report.get("findings", [])

    username_only = findings and all(
        f.get("category") == "social" and f.get("field") == "username"
        for f in findings
    )

    if username_only:
        platforms = [f.get("source", "unknown").replace("username_recon/", "") for f in findings]
        evidence = ", ".join(f"#{i}" for i in range(1, len(findings) + 1))

        analysis = f"""SUMMARY:
The findings show that the same username appears across multiple public platforms. This is an observed public-source match only.

CONFIRMED OBSERVATIONS:
- The username appears on {len(findings)} public platform checks.
  Confidence: High
  Evidence: findings {evidence}

- Platforms observed: {", ".join(platforms)}.
  Confidence: High
  Evidence: findings {evidence}

POSSIBLE LEADS:
- Manually verify whether each listed profile actually belongs to the intended subject before drawing conclusions.
  Confidence: Medium
  Evidence: findings {evidence}

RISK INDICATORS:
No confirmed risk indicators.

RECOMMENDED NEXT STEPS:
- Review each source URL manually.
- Confirm account ownership before using the findings in any decision.
- Do not treat username matches as proof of identity, compromise, or suspicious activity."""
    else:
        result = ai.analyze_findings(findings)
        analysis = result.get("analysis", "No AI analysis generated.")

    report_dir = os.path.dirname(json_path)
    report_name = os.path.splitext(os.path.basename(json_path))[0]
    final_path = os.path.join(report_dir, f"{report_name}_FINAL.md")

    target = report.get("target", {})
    findings = report.get("findings", [])
    summary = report.get("summary", {})

    lines = []
    lines.append("# BLACK RAVEN Final Report")
    lines.append("")
    lines.append("## Target")
    lines.append("")
    lines.append(f"- Name: {target.get('name', 'N/A')}")
    lines.append(f"- Username: {target.get('username', 'N/A')}")
    lines.append(f"- Generated: {datetime.datetime.utcnow().isoformat()}Z")
    lines.append("")
    lines.append("## Collection Summary")
    lines.append("")
    lines.append(f"- Total findings: {len(findings)}")
    if summary:
        for key, value in summary.items():
            lines.append(f"- {key}: {value}")
    lines.append("")
    lines.append("## AI Analysis")
    lines.append("")
    lines.append(analysis)
    lines.append("")
    lines.append("## Source Findings")
    lines.append("")
    for i, finding in enumerate(findings, 1):
        category = finding.get("category", "unknown")
        source = finding.get("source", "unknown")
        field = finding.get("field", "value")
        value = finding.get("value", "")
        url = finding.get("url", "")
        lines.append(f"{i}. [{category}] {source} - {field}: {value}")
        if url:
            lines.append(f"   - URL: {url}")

    final_text = "\n".join(lines) + "\n"

    bad_terms = [
        "credential leaks",
        "unauthorized access",
        "coordinated effort",
        "multiple identities",
        "risk of credential",
    ]

    username_only = findings and all(
        finding.get("category") == "social" and finding.get("field") == "username"
        for finding in findings
    )

    if username_only and any(term in final_text.lower() for term in bad_terms):
        platforms = [
            finding.get("source", "unknown").replace("username_recon/", "")
            for finding in findings
        ]
        evidence = ", ".join(f"#{i}" for i in range(1, len(findings) + 1))

        safe_analysis = f"""SUMMARY:
The findings show that the same username appears across multiple public platform checks. This is an observed public-source match only.

CONFIRMED OBSERVATIONS:
- The username appears on {len(findings)} public platform checks.
  Confidence: High
  Evidence: findings {evidence}

- Platforms observed: {", ".join(platforms)}.
  Confidence: High
  Evidence: findings {evidence}

POSSIBLE LEADS:
- Manually verify whether each listed profile actually belongs to the intended subject before drawing conclusions.
  Confidence: Medium
  Evidence: findings {evidence}

RISK INDICATORS:
No confirmed risk indicators.

RECOMMENDED NEXT STEPS:
- Review each source URL manually.
- Confirm account ownership before using the findings in any decision.
- Do not treat username matches as proof of identity, compromise, or suspicious activity."""

        start = final_text.find("## AI Analysis")
        end = final_text.find("## Source Findings")
        if start != -1 and end != -1:
            final_text = (
                final_text[:start]
                + "## AI Analysis\n\n"
                + safe_analysis
                + "\n\n"
                + final_text[end:]
            )

    with open(final_path, "w") as f:
        f.write(final_text)

    print(f"{Fore.GREEN}[+] Final report saved to: {final_path}{Style.RESET_ALL}")


def write_latest_final_report():
    output_dir = os.path.expanduser("~/Projects/blackraven/output")
    json_files = sorted(
        p for p in Path(output_dir).glob("blackraven_report_*.json")
        if not p.name.endswith("_ai_analysis.json")
    )

    if not json_files:
        print(f"{Fore.RED}[!] No BLACK RAVEN reports found in {output_dir}{Style.RESET_ALL}")
        return

    latest = str(json_files[-1])
    print(f"{Fore.CYAN}[+] Latest report: {latest}{Style.RESET_ALL}")
    write_final_report(latest)



def markdown_to_html(markdown_text: str, title: str = "BLACK RAVEN Final Report") -> str:
    """Small built-in Markdown-to-HTML renderer for final reports."""
    import html

    lines = markdown_text.splitlines()
    body = []
    in_list = False

    def close_list():
        nonlocal in_list
        if in_list:
            body.append("</ul>")
            in_list = False

    for raw in lines:
        line = raw.rstrip()

        if line.startswith("# "):
            close_list()
            body.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            close_list()
            body.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip() == "":
            close_list()
            body.append("")
        else:
            close_list()
            body.append(f"<p>{html.escape(line)}</p>")

    close_list()

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
body {{
    margin: 0;
    background: #070707;
    color: #e8e8e8;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    line-height: 1.55;
}}
main {{
    max-width: 1100px;
    margin: 40px auto;
    padding: 32px;
    border: 1px solid #7a0b0b;
    background: #101010;
}}
h1 {{
    color: #e00000;
    font-size: 38px;
    letter-spacing: 0;
}}
h2 {{
    color: #ff2020;
    border-bottom: 1px solid #333;
    padding-bottom: 8px;
    margin-top: 34px;
}}
p, li {{
    font-size: 15px;
}}
ul {{
    padding-left: 24px;
}}
li {{
    margin: 7px 0;
}}
</style>
</head>
<body>
<main>
{chr(10).join(body)}
</main>
</body>
</html>
"""


def export_latest_final_html():
    output_dir = Path(os.path.expanduser("~/Projects/blackraven/output"))
    final_files = sorted(output_dir.glob("*_FINAL.md"), key=lambda p: p.stat().st_mtime)

    if not final_files:
        print(f"{Fore.RED}[!] No final Markdown reports found in {output_dir}{Style.RESET_ALL}")
        return

    latest = final_files[-1]
    markdown_text = latest.read_text()
    html_text = markdown_to_html(markdown_text)
    html_path = latest.with_suffix(".html")
    html_path.write_text(html_text)

    print(f"{Fore.GREEN}[+] Final HTML report saved to: {html_path}{Style.RESET_ALL}")



def main():
    """CLI entry point."""
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == 'analyze' and len(sys.argv) > 2:
            analyze_json_report(sys.argv[2])
        elif cmd == 'latest':
            analyze_latest_report()
        elif cmd == 'interactive':
            interactive_analysis()
        elif cmd == 'summary' and len(sys.argv) > 2:
            ai = RavenAI()
            if ai.model:
                with open(sys.argv[2]) as f:
                    report = json.load(f)
                summary = ai.generate_report_summary(report)
                print(f"\n{Fore.WHITE}{summary}{Style.RESET_ALL}")
        elif cmd == 'final':
            if len(sys.argv) > 2:
                write_final_report(sys.argv[2])
            else:
                write_latest_final_report()
        elif cmd == 'html':
            export_latest_final_html()
        else:
            print(f"Usage:")
            print(f"  python raven_ai.py latest              Analyze most recent report")
            print(f"  python raven_ai.py analyze <file.json>  Analyze specific report")
            print(f"  python raven_ai.py summary <file.json>  Quick summary of report")
            print(f"  python raven_ai.py interactive          Interactive AI analysis mode")
            print(f"  python raven_ai.py final                Create final Markdown report")
            print(f"  python raven_ai.py final <file.json>    Final report for specific file")
            print(f"  python raven_ai.py html                 Export latest final report to HTML")
    else:
        analyze_latest_report()


if __name__ == "__main__":
    main()
