#!/usr/bin/env python3
"""
BLACK RAVEN — Open Source Intelligence Toolkit
R&D on OSINT | CSA Group Project - OSINT R&D
"""

import argparse
import csv
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any
from pathlib import Path
import webbrowser

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    print("[!] requests library required. Install: pip install requests")
    sys.exit(1)

try:
    from bs4 import BeautifulSoup
except ImportError:
                    None

try:
    import phonenumbers
    from phonenumbers import carrier, geocoder, timezone as pn_timezone
except ImportError:
    phonenumbers = None

try:
    import dns.resolver
except ImportError:
    dns = None

try:
    import whois
except ImportError:
    whois = None

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    COLOR = True
except ImportError:
    COLOR = False
    class Fore: RED = GREEN = YELLOW = BLUE = CYAN = MAGENTA = WHITE = RESET = ''
    class Style: BRIGHT = DIM = NORMAL = ''

VERSION = "1.0.0"
APP_NAME = "BLACK RAVEN"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

BANNER = f"""
{Fore.RED}╔══════════════════════════════════════════════════════════════════════════════════╗
{Fore.RED}║{Style.RESET_ALL}                                                                                {Fore.RED}║
{Fore.RED}║{Fore.WHITE}{Style.BRIGHT}     ██████╗ ██╗      █████╗  ██████╗██╗  ██╗    ██████╗  █████╗ ██╗   ██╗███████╗███╗   ██╗{Fore.RED}║
{Fore.RED}║{Fore.WHITE}{Style.BRIGHT}     ██╔══██╗██║     ██╔══██╗██╔════╝██║ ██╔╝    ██╔══██╗██╔══██╗██║   ██║██╔════╝████╗  ██║{Fore.RED}║
{Fore.RED}║{Fore.RED}{Style.BRIGHT}     ██████╔╝██║     ███████║██║     █████╔╝     ██████╔╝███████║╚██╗ ██╔╝█████╗  ██╔██╗ ██║{Fore.RED}║
{Fore.RED}║{Fore.RED}{Style.BRIGHT}     ██╔══██╗██║     ██╔══██║██║     ██╔═██╗     ██╔══██╗██╔══██║ ╚████╔╝ ██╔══╝  ██║╚██╗██║{Fore.RED}║
{Fore.RED}║{Fore.MAGENTA}{Style.BRIGHT}     ██████╔╝███████╗██║  ██║╚██████╗██║  ██╗    ██║  ██║██║  ██║  ╚██╔╝  ███████╗██║ ╚████║{Fore.RED}║
{Fore.RED}║{Fore.MAGENTA}{Style.BRIGHT}     ╚═════╝ ╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝    ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝  ╚═══╝{Fore.RED}║
{Fore.RED}║{Style.RESET_ALL}                                                                                {Fore.RED}║
{Fore.RED}╠══════════════════════════════════════════════════════════════════════════════════╣
{Fore.RED}║{Fore.CYAN}{Style.BRIGHT}           BLACK RAVEN — Open Source Intelligence Toolkit               {Fore.RED}║
{Fore.RED}║{Fore.CYAN}        R&D on OSINT | CSA Group Project - OSINT R&D                            {Fore.RED}║
{Fore.RED}╚══════════════════════════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""

SOCIAL_PLATFORMS = {
    "github":     {"url": "https://github.com/{username}", "check": "exists"},
    "twitter":    {"url": "https://twitter.com/{username}", "check": "exists"},
    "instagram":  {"url": "https://www.instagram.com/{username}/", "check": "exists"},
    "reddit":     {"url": "https://www.reddit.com/user/{username}", "check": "exists"},
    "linkedin":   {"url": "https://www.linkedin.com/in/{username}", "check": "exists"},
    "facebook":   {"url": "https://www.facebook.com/{username}", "check": "exists"},
    "youtube":    {"url": "https://www.youtube.com/@{username}", "check": "exists"},
    "tiktok":     {"url": "https://www.tiktok.com/@{username}", "check": "exists"},
    "pinterest":  {"url": "https://www.pinterest.com/{username}/", "check": "exists"},
    "snapchat":   {"url": "https://www.snapchat.com/add/{username}", "check": "exists"},
    "telegram":   {"url": "https://t.me/{username}", "check": "exists"},
    "discord":    {"url": "https://discord.com/users/{username}", "check": "exists"},
    "medium":     {"url": "https://medium.com/@{username}", "check": "exists"},
    "dev.to":     {"url": "https://dev.to/{username}", "check": "exists"},
    "hackernews": {"url": "https://news.ycombinator.com/user?id={username}", "check": "exists"},
    "keybase":    {"url": "https://keybase.io/{username}", "check": "exists"},
    "about.me":   {"url": "https://about.me/{username}", "check": "exists"},
    "angel.co":   {"url": "https://angel.co/u/{username}", "check": "exists"},
    "behance":    {"url": "https://www.behance.net/{username}", "check": "exists"},
    "dribbble":   {"url": "https://dribbble.com/{username}", "check": "exists"},
    "flickr":     {"url": "https://www.flickr.com/people/{username}/", "check": "exists"},
    "pastebin":   {"url": "https://pastebin.com/u/{username}", "check": "exists"},
    "replit":     {"url": "https://replit.com/@{username}", "check": "exists"},
    "twitch":     {"url": "https://www.twitch.tv/{username}", "check": "exists"},
    "vimeo":      {"url": "https://vimeo.com/{username}", "check": "exists"},
    "wordpress":  {"url": "https://{username}.wordpress.com/", "check": "exists"},
    "steam":      {"url": "https://steamcommunity.com/id/{username}", "check": "exists"},
    "spotify":    {"url": "https://open.spotify.com/user/{username}", "check": "exists"},
    "patreon":    {"url": "https://www.patreon.com/{username}", "check": "exists"},
    "signal":     {"url": "https://signal.me/#p/{username}", "check": "exists"},
    "xing":       {"url": "https://www.xing.com/profile/{username}", "check": "exists"},
    "gravatar":   {"url": "https://gravatar.com/{username}", "check": "exists"},
}

GOOGLE_DORKS = {
    "people_search": [
        '"{first} {last}" site:linkedin.com/in',
        '"{first} {last}" site:facebook.com',
        '"{first} {last}" site:twitter.com',
        '"{first} {last}" site:instagram.com',
        '"{first} {last}" site:github.com',
        '"{first} {last}" site:about.me',
        '"{first} {last}" site:keybase.io',
        '"{first} {last}" intitle:"resume"',
        '"{first} {last}" intitle:"CV" filetype:pdf',
    ],
    "breaches_data": [
        '"{email}" site:pastebin.com',
        '"{email}" site:hashes.org',
        '"{email}" site:pastebin.com password',
        '"{email}" leaked',
        '"{email}" breach',
        '"{username}" site:pastebin.com',
    ],
    "docs_files": [
        '"{first} {last}" filetype:pdf',
        '"{first} {last}" filetype:docx',
        '"{first} {last}" filetype:xlsx',
        '"{first} {last}" filetype:csv',
    ],
    "contact_info": [
        '"{email}" site:github.com',
        '"{email}" site:gitlab.com',
        '"{email}" site:bitbucket.org',
        '"{phone}" site:facebook.com',
        '"{phone}" site:whatsapp.com',
        '"{phone}" site:telegram.me',
    ],
}

REQUEST_TIMEOUT = 15
MAX_RETRIES = 3


class Logger:
    DEBUG = 0
    INFO = 1
    WARN = 2
    ERROR = 3
    
    def __init__(self, verbose: bool = False):
        self.level = self.DEBUG if verbose else self.INFO
    
    def _color(self, text: str, color, style=Style.NORMAL) -> str:
        if COLOR:
            return f"{color}{style}{text}{Style.RESET_ALL}"
        return text
    
    def debug(self, msg: str):
        if self.level <= self.DEBUG:
            print(f"  [.] {msg}")
    
    def info(self, msg: str):
        if self.level <= self.INFO:
            print(f"  [{self._color('+', Fore.GREEN)}] {msg}")
    
    def warn(self, msg: str):
        if self.level <= self.WARN:
            print(f"  [{self._color('!', Fore.YELLOW)}] {msg}")
    
    def error(self, msg: str):
        if self.level <= self.ERROR:
            print(f"  [{self._color('-', Fore.RED)}] {msg}")
    
    def result(self, msg: str):
        if self.level <= self.INFO:
            print(f"  [{self._color('→', Fore.CYAN, Style.BRIGHT)}] {msg}")
    
    def section(self, msg: str):
        if self.level <= self.INFO:
            print(f"\n{self._color('═══', Fore.RED)} {self._color(msg, Fore.RED, Style.BRIGHT)}")
    
    def raw(self, msg: str):
        print(msg)


@dataclass
class Finding:
    source: str
    category: str
    field: str
    value: str
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class Target:
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    usernames: List[str] = field(default_factory=list)
    emails: List[str] = field(default_factory=list)
    phones: List[str] = field(default_factory=list)
    domains: List[str] = field(default_factory=list)
    ips: List[str] = field(default_factory=list)
    
    def get_dork_data(self) -> Dict[str, str]:
        data = {}
        if self.first_name and self.last_name:
            data["first"] = self.first_name
            data["last"] = self.last_name
        elif self.name and len(self.name.split()) >= 2:
            parts = self.name.split()
            data["first"] = parts[0]
            data["last"] = parts[-1]
        if self.emails:
            data["email"] = self.emails[0]
        if self.usernames:
            data["username"] = self.usernames[0]
        if self.phones:
            data["phone"] = self.phones[0]
        return data
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class Report:
    target: Target
    findings: List[Finding] = field(default_factory=list)
    start_time: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())
    end_time: Optional[str] = None
    modules_run: List[str] = field(default_factory=list)
    summary: Dict[str, int] = field(default_factory=dict)
    correlations: Dict[str, Any] = field(default_factory=dict)
    
    def add_findings(self, findings: List[Finding]):
        self.findings.extend(findings)
    
    def finalize(self):
        self.end_time = datetime.datetime.utcnow().isoformat()
        categories = {}
        for f in self.findings:
            categories[f.category] = categories.get(f.category, 0) + 1
        self.summary = categories
    
    def to_dict(self) -> Dict:
        return {
            "tool": APP_NAME,
            "version": VERSION,
            "target": self.target.to_dict(),
            "start_time": self.start_time,
            "end_time": self.end_time,
            "modules_run": self.modules_run,
            "total_findings": len(self.findings),
            "summary": self.summary,
            "correlations": self.correlations,
            "findings": [f.to_dict() for f in self.findings],
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, default=str)


class HttpClient:
    def __init__(self, timeout: int = REQUEST_TIMEOUT, max_retries: int = MAX_RETRIES):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/json,*/*",
            "Accept-Language": "en-US,en;q=0.9",
        })
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy, pool_connections=20, pool_maxsize=40)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self._last_request = 0.0
        self._min_delay = 0.5
    
    def _rate_limit(self):
        elapsed = time.time() - self._last_request
        if elapsed < self._min_delay:
            time.sleep(self._min_delay - elapsed)
        self._last_request = time.time()
    
    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        self._rate_limit()
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("allow_redirects", True)
        try:
            resp = self.session.get(url, **kwargs)
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException:
            return None
    
    def get_json(self, url: str, **kwargs) -> Optional[Dict]:
        resp = self.get(url, **kwargs)
        if resp and resp.headers.get("content-type", "").startswith("application/json"):
            try:
                return resp.json()
            except (json.JSONDecodeError, ValueError):
                return None
        return None
    
    def close(self):
        self.session.close()


class UsernameRecon:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
        self.platforms = SOCIAL_PLATFORMS
    
    def check_platform(self, username: str, platform: str, config: Dict) -> Optional[Finding]:
        url = config["url"].format(username=urllib.parse.quote(username))
        try:
            resp = self.http.get(url, allow_redirects=True)
            if resp is None:
                return None
            status = resp.status_code
            final_url = resp.url
            exists = False
            if config["check"] == "exists":
                if status == 200:
                    not_found_patterns = [
                        "page not found", "doesn't exist", "not found", "no user",
                        "this page is not available", "couldn't find", "sorry",
                        "this account doesn't exist", "user not found",
                    ]
                    body_lower = resp.text.lower()[:1000] if resp.text else ""
                    if not any(p in body_lower for p in not_found_patterns):
                        exists = True
                elif status in (301, 302):
                    if "login" not in final_url.lower() and "signup" not in final_url.lower():
                        exists = True
                elif status == 403:
                    exists = True
            if exists:
                return Finding(
                    source=f"username_recon/{platform}",
                    category="social",
                    field="username",
                    value=username,
                    confidence=0.8,
                    metadata={"platform": platform, "profile_url": url, "status_code": status, "final_url": final_url}
                )
        except Exception:
            pass
        return None
    
    def search(self, username: str, max_workers: int = 15) -> List[Finding]:
        self.log.section(f"Username Reconnaissance: {username}")
        findings = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self.check_platform, username, plat, config): plat
                for plat, config in self.platforms.items()
            }
            for future in as_completed(futures):
                platform = futures[future]
                try:
                    result = future.result()
                    if result:
                        findings.append(result)
                        self.log.result(f"Found on {platform}: {result.metadata['profile_url']}")
                except Exception as e:
                    self.log.debug(f"Error checking {platform}: {e}")
        self.log.info(f"Found {len(findings)} social media accounts for '{username}'")
        return findings


class EmailIntelligence:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
    
    @staticmethod
    def validate_format(email: str) -> Dict:
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        valid = bool(re.match(pattern, email))
        domain = email.split('@')[1] if valid and '@' in email else None
        return {"valid_format": valid, "email": email, "domain": domain, "local_part": email.split('@')[0] if valid else None}
    
    def check_emailrep(self, email: str) -> Optional[Finding]:
        url = f"https://emailrep.io/{urllib.parse.quote(email)}"
        data = self.http.get_json(url)
        if not data:
            return None
        return Finding(
            source="emailrep.io",
            category="email",
            field="reputation",
            value=email,
            confidence=0.85,
            metadata={
                "email": email,
                "reputation": data.get("reputation", "unknown"),
                "suspicious": data.get("suspicious", False),
                "credentials_leaked": data.get("credentials_leaked", False),
                "data_breach": data.get("data_breach", False),
                "malicious_activity": data.get("malicious_activity", False),
                "spam": data.get("spam", False),
                "references": data.get("references", 0),
            }
        )
    
    def check_hibp_breaches(self, email: str, api_key: Optional[str] = None) -> Optional[List[Finding]]:
        if not api_key:
            return None
        url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{urllib.parse.quote(email)}"
        headers = {"hibp-api-key": api_key}
        data = self.http.get_json(url, headers=headers)
        if data is None:
            return None
        findings = []
        for breach in data:
            findings.append(Finding(
                source="haveibeenpwned",
                category="breach",
                field="email",
                value=email,
                confidence=0.95,
                metadata={
                    "breach_name": breach.get("Name"),
                    "domain": breach.get("Domain"),
                    "breach_date": breach.get("BreachDate"),
                    "data_classes": breach.get("DataClasses", []),
                    "pwn_count": breach.get("PwnCount"),
                }
            ))
        return findings
    
    def search(self, email: str, hibp_api_key: Optional[str] = None) -> List[Finding]:
        self.log.section(f"Email Intelligence: {email}")
        findings = []
        validation = self.validate_format(email)
        if not validation["valid_format"]:
            self.log.error(f"Invalid email format: {email}")
            return findings
        self.log.result(f"Valid format | Domain: {validation['domain']}")
        rep_result = self.check_emailrep(email)
        if rep_result:
            findings.append(rep_result)
            meta = rep_result.metadata
            if meta.get("credentials_leaked"):
                self.log.warn("Credentials leaked in data breach!")
            self.log.result(f"Reputation: {meta.get('reputation')} | Suspicious: {meta.get('suspicious')}")
        hibp_results = self.check_hibp_breaches(email, hibp_api_key)
        if hibp_results:
            findings.extend(hibp_results)
            for f in hibp_results:
                self.log.warn(f"Breach found: {f.metadata['breach_name']} ({f.metadata.get('breach_date', 'N/A')})")
        self.log.info(f"Email intelligence complete — {len(findings)} findings")
        return findings


class PhoneAnalysis:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
    
    def analyze(self, phone: str, default_region: str = "US") -> List[Finding]:
        self.log.section(f"Phone Analysis: {phone}")
        findings = []
        if phonenumbers is None:
            self.log.error("phonenumbers library not installed. Skipping phone analysis.")
            return findings
        try:
            parsed = phonenumbers.parse(phone, default_region)
            if not phonenumbers.is_valid_number(parsed):
                self.log.error(f"Invalid phone number: {phone}")
                return findings
            national = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)
            international = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
            e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
            self.log.result(f"National: {national}")
            self.log.result(f"International: {international}")
            self.log.result(f"E.164: {e164}")
            findings.append(Finding(
                source="phonenumbers",
                category="phone",
                field="validation",
                value=e164,
                confidence=1.0,
                metadata={
                    "national_format": national, "international_format": international,
                    "e164_format": e164, "country_code": parsed.country_code,
                    "national_number": parsed.national_number, "valid": True,
                }
            ))
            carrier_name = carrier.name_for_number(parsed, "en")
            if carrier_name:
                findings.append(Finding(
                    source="phonenumbers/carrier", category="phone",
                    field="carrier", value=carrier_name, confidence=0.7,
                    metadata={"phone": e164, "carrier": carrier_name}
                ))
                self.log.result(f"Carrier: {carrier_name}")
            location = geocoder.description_for_number(parsed, "en")
            if location:
                findings.append(Finding(
                    source="phonenumbers/geocoder", category="phone",
                    field="location", value=location, confidence=0.6,
                    metadata={"phone": e164, "location": location}
                ))
                self.log.result(f"Location: {location}")
            timezones = pn_timezone.time_zones_for_number(parsed)
            if timezones:
                findings.append(Finding(
                    source="phonenumbers/timezone", category="phone",
                    field="timezone", value=", ".join(timezones), confidence=0.5,
                    metadata={"phone": e164, "timezones": list(timezones)}
                ))
                self.log.result(f"Timezone(s): {', '.join(timezones)}")
        except Exception as e:
            self.log.error(f"Phone analysis error: {e}")
        self.log.info(f"Phone analysis complete — {len(findings)} findings")
        return findings


class DomainEnumeration:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
    
    def whois_lookup(self, domain: str) -> Optional[Finding]:
        if whois is None:
            return None
        try:
            w = whois.whois(domain)
            if w and w.get("domain_name"):
                return Finding(
                    source="whois", category="domain", field="whois", value=domain, confidence=0.9,
                    metadata={
                        "domain": domain, "registrar": w.get("registrar"),
                        "creation_date": str(w.get("creation_date")),
                        "expiration_date": str(w.get("expiration_date")),
                        "name_servers": w.get("name_servers", []),
                        "org": w.get("org"), "country": w.get("country"),
                        "emails": w.get("emails", []), "registrant_name": w.get("name"),
                    }
                )
        except Exception as e:
            self.log.debug(f"WHOIS lookup failed for {domain}: {e}")
        return None
    
    def dns_records(self, domain: str) -> List[Finding]:
        findings = []
        if dns is None:
            return findings
        record_types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA"]
        resolver = dns.resolver.Resolver()
        resolver.timeout = 5
        resolver.lifetime = 5
        for rtype in record_types:
            try:
                answers = resolver.resolve(domain, rtype)
                records = [str(r) for r in answers]
                if records:
                    findings.append(Finding(
                        source="dns_enum", category="domain",
                        field=f"dns_{rtype.lower()}", value=domain, confidence=1.0,
                        metadata={"record_type": rtype, "records": records, "domain": domain}
                    ))
                    for r in records:
                        self.log.result(f"DNS {rtype}: {r}")
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                self.log.debug(f"DNS {rtype} lookup failed: {e}")
        return findings
    
    def search(self, domain: str) -> List[Finding]:
        self.log.section(f"Domain Enumeration: {domain}")
        findings = []
        whois_result = self.whois_lookup(domain)
        if whois_result:
            findings.append(whois_result)
            meta = whois_result.metadata
            self.log.result(f"Registrar: {meta.get('registrar', 'N/A')}")
            self.log.result(f"Created: {meta.get('creation_date', 'N/A')}")
            if meta.get("registrant_name"):
                self.log.result(f"Registrant: {meta['registrant_name']}")
        dns_findings = self.dns_records(domain)
        findings.extend(dns_findings)
        self.log.info(f"Domain enumeration complete — {len(findings)} findings")
        return findings


class IPGeolocation:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
    
    def analyze(self, ip: str) -> List[Finding]:
        self.log.section(f"IP Geolocation: {ip}")
        findings = []
        url = f"http://ip-api.com/json/{urllib.parse.quote(ip)}"
        data = self.http.get_json(url)
        if data and data.get("status") == "success":
            findings.append(Finding(
                source="ip-api.com", category="ip", field="geolocation", value=ip, confidence=0.9,
                metadata={
                    "ip": ip, "country": data.get("country"), "country_code": data.get("countryCode"),
                    "region": data.get("regionName"), "city": data.get("city"), "zip": data.get("zip"),
                    "lat": data.get("lat"), "lon": data.get("lon"), "isp": data.get("isp"),
                    "org": data.get("org"), "as": data.get("as"), "timezone": data.get("timezone"),
                }
            ))
            self.log.result(f"Location: {data.get('city', 'N/A')}, {data.get('regionName', 'N/A')}, {data.get('country', 'N/A')}")
            self.log.result(f"ISP: {data.get('isp', 'N/A')} | ASN: {data.get('as', 'N/A')}")
        else:
            self.log.error(f"IP geolocation failed for {ip}")
        self.log.info(f"IP analysis complete — {len(findings)} findings")
        return findings


class GoogleDorking:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
        self.dork_categories = GOOGLE_DORKS
    
    def search(self, dork_data: Dict[str, str]) -> List[Finding]:
        self.log.section("Google Dorking")
        findings = []
        if not dork_data:
            self.log.warn("No target data available for dorking")
            return findings
        for category, dorks in self.dork_categories.items():
            for dork_template in dorks:
                try:
                    dork = dork_template.format(**dork_data)
                except KeyError:
                    continue
                findings.append(Finding(
                    source="google_dork", category="dork", field=category, value=dork, confidence=0.5,
                    metadata={
                        "category": category, "dork_query": dork,
                        "search_url": f"https://www.google.com/search?q={urllib.parse.quote(dork)}",
                    }
                ))
                self.log.result(f"[{category}] {dork}")
        self.log.info(f"Generated {len(findings)} dork queries")
        return findings


class BreachLookup:
    def __init__(self, http: HttpClient, log: Logger):
        self.http = http
        self.log = log
    
    def search(self, target: Target, hibp_key: Optional[str] = None, dehashed_key: Optional[str] = None) -> List[Finding]:
        self.log.section("Data Breach Lookup")
        self.log.info("Breach lookup module ready (requires API keys for external sources)")
        return []


class CorrelationEngine:
    """Correlate OSINT findings and preserve evidence quality."""

    SOURCE_RELIABILITY = {
        "phonenumbers": 0.95,
        "phonenumbers/carrier": 0.75,
        "phonenumbers/geocoder": 0.65,
        "phonenumbers/timezone": 0.55,
        "ip-api.com": 0.85,
        "dns_enum": 0.95,
        "whois": 0.85,
        "emailrep": 0.80,
        "google_dork": 0.50,
    }

    def __init__(self, log: Logger):
        self.log = log

    def _normalise(self, value: Any) -> str:
        if value is None:
            return ""
        return " ".join(str(value).strip().lower().split())

    def _source_weight(self, source: str) -> float:
        return self.SOURCE_RELIABILITY.get(source, 0.60)

    def _build_location_intelligence(self, findings: List[Finding]) -> Dict[str, Any]:
        buckets = {
            "country": {},
            "region": {},
            "city": {},
            "postal_area": {},
            "street_address": {},
        }

        evidence = []

        for finding in findings:
            metadata = finding.metadata or {}
            source_weight = self._source_weight(finding.source)

            if finding.category == "ip":
                fields = [
                    ("country", "country"),
                    ("region", "region"),
                    ("city", "city"),
                    ("zip", "postal_area"),
                ]

                for metadata_field, precision in fields:
                    value = metadata.get(metadata_field)

                    if not value:
                        continue

                    key = self._normalise(value)

                    if key not in buckets[precision]:
                        buckets[precision][key] = {
                            "value": value,
                            "sources": set(),
                            "weight": 0.0,
                        }

                    buckets[precision][key]["sources"].add(finding.source)
                    buckets[precision][key]["weight"] += (
                        source_weight * finding.confidence
                    )

                    evidence.append({
                        "source": finding.source,
                        "type": "ip_geolocation",
                        "precision": precision,
                        "value": value,
                        "confidence": finding.confidence,
                    })

            elif finding.category == "phone" and finding.field == "location":
                value = finding.value

                if value:
                    key = self._normalise(value)

                    if key not in buckets["region"]:
                        buckets["region"][key] = {
                            "value": value,
                            "sources": set(),
                            "weight": 0.0,
                        }

                    buckets["region"][key]["sources"].add(finding.source)
                    buckets["region"][key]["weight"] += (
                        source_weight * finding.confidence
                    )

                    evidence.append({
                        "source": finding.source,
                        "type": "phone_geographic_indicator",
                        "precision": "region",
                        "value": value,
                        "confidence": finding.confidence,
                    })

            elif metadata.get("address_type") == "public_business":
                value = finding.value

                if value:
                    key = self._normalise(value)

                    if key not in buckets["street_address"]:
                        buckets["street_address"][key] = {
                            "value": value,
                            "sources": set(),
                            "weight": 0.0,
                        }

                    buckets["street_address"][key]["sources"].add(
                        finding.source
                    )
                    buckets["street_address"][key]["weight"] += (
                        source_weight * finding.confidence
                    )

                    evidence.append({
                        "source": finding.source,
                        "type": "public_business_address",
                        "precision": "street_address",
                        "value": value,
                        "confidence": finding.confidence,
                    })

        consensus = {}

        for precision, candidates in buckets.items():
            if not candidates:
                continue

            ranked = sorted(
                candidates.values(),
                key=lambda item: (
                    len(item["sources"]),
                    item["weight"],
                ),
                reverse=True,
            )

            best = ranked[0]
            source_count = len(best["sources"])

            confidence = min(
                0.98,
                0.45
                + min(source_count * 0.12, 0.36)
                + min(best["weight"] * 0.10, 0.17),
            )

            consensus[precision] = {
                "value": best["value"],
                "confidence": round(confidence, 2),
                "independent_sources": source_count,
                "sources": sorted(best["sources"]),
                "status": (
                    "CORROBORATED"
                    if source_count >= 2
                    else "SINGLE_SOURCE"
                ),
            }

        # Select the most defensible location, not simply the most
        # geographically precise field available.
        #
        # A postal code from one IP source should not automatically
        # outrank a city or region. Corroboration and source quality
        # are considered before increasing precision.

        selection_rules = [
            ("street_address", 2, 0.75),
            ("postal_area", 2, 0.75),
            ("city", 2, 0.70),
            ("city", 1, 0.80),
            ("region", 2, 0.70),
            ("region", 1, 0.80),
            ("country", 2, 0.70),
            ("country", 1, 0.80),
        ]

        selected_precision = None

        for precision, minimum_sources, minimum_confidence in selection_rules:
            candidate = consensus.get(precision)

            if not candidate:
                continue

            if (
                candidate["independent_sources"] >= minimum_sources
                and candidate["confidence"] >= minimum_confidence
            ):
                selected_precision = precision
                break

        # If nothing passes the stronger thresholds, fall back to the
        # most reliable available city/region/country rather than using
        # a single-source postal code as the headline location.
        if selected_precision is None:
            for precision in ("city", "region", "country"):
                candidate = consensus.get(precision)

                if candidate:
                    selected_precision = precision
                    break

        result = {
            "status": "NO_LOCATION_EVIDENCE",
            "precision": None,
            "location": None,
            "confidence": 0.0,
            "consensus": consensus,
            "evidence": evidence,
            "limitations": [
                "IP geolocation represents an approximate network location.",
                "Telephone numbering data does not establish a live physical location.",
                "Private residential addresses are not inferred from approximate signals.",
            ],
        }

        if selected_precision:
            selected = consensus[selected_precision]

            result.update({
                "status": selected["status"],
                "precision": selected_precision,
                "location": selected["value"],
                "confidence": selected["confidence"],
            })

        return result

    def correlate(self, findings: List[Finding]) -> Dict[str, Any]:
        self.log.section("Correlation Analysis")

        correlations = {
            "email_username_links": [],
            "email_domain_links": [],
            "domain_dns_links": [],
            "location_intelligence": {},
            "data_quality_metrics": {},
        }

        username_platforms = {}

        for finding in findings:
            if finding.category == "social":
                username = self._normalise(finding.value)
                platform = finding.metadata.get("platform", "unknown")

                if username:
                    username_platforms.setdefault(username, []).append(platform)

        for finding in findings:
            if finding.category != "email":
                continue

            if "@" not in finding.value:
                continue

            local, domain = finding.value.split("@", 1)

            local_key = self._normalise(local)

            if local_key in username_platforms:
                correlations["email_username_links"].append({
                    "email": finding.value,
                    "username": local,
                    "platforms_found": sorted(
                        set(username_platforms[local_key])
                    ),
                    "relationship": "email_local_part_matches_username",
                })

            correlations["email_domain_links"].append({
                "email": finding.value,
                "domain": domain,
                "relationship": "email_domain",
            })

        for finding in findings:
            if finding.category != "domain":
                continue

            if not finding.field.startswith("dns_"):
                continue

            records = finding.metadata.get("records", [])

            for record in records:
                correlations["domain_dns_links"].append({
                    "domain": finding.metadata.get(
                        "domain",
                        finding.value
                    ),
                    "record_type": finding.metadata.get("record_type"),
                    "record": record,
                    "relationship": "domain_dns_record",
                })

        correlations["location_intelligence"] = (
            self._build_location_intelligence(findings)
        )

        sources = sorted(set(f.source for f in findings))
        categories = sorted(set(f.category for f in findings))

        confidence_values = []

        for finding in findings:
            try:
                confidence_values.append(
                    max(0.0, min(1.0, float(finding.confidence)))
                )
            except (TypeError, ValueError):
                pass

        correlations["data_quality_metrics"] = {
            "total_findings": len(findings),
            "unique_sources": len(sources),
            "unique_categories": len(categories),
            "sources": sources,
            "categories": categories,
            "average_confidence": round(
                sum(confidence_values) / len(confidence_values),
                3
            ) if confidence_values else 0.0,
            "high_confidence_findings": sum(
                1 for value in confidence_values if value >= 0.80
            ),
        }

        self.log.result(f"Total findings: {len(findings)}")
        self.log.result(f"Data sources: {len(sources)}")
        self.log.result(f"Categories: {len(categories)}")

        if correlations["email_username_links"]:
            self.log.result(
                "Email-Username links: "
                + str(len(correlations["email_username_links"]))
            )

        location = correlations["location_intelligence"]

        if location.get("location"):
            self.log.result(
                "Location: "
                + str(location["location"])
                + " | precision="
                + str(location["precision"])
                + " | confidence="
                + str(int(location["confidence"] * 100))
                + "%"
            )

        return correlations


class ReportGenerator:
    def __init__(self, log: Logger, output_dir: str = "output"):
        self.log = log
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def _timestamp_file(self, base: str, ext: str) -> Path:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        return self.output_dir / f"{base}_{ts}.{ext}"
    
    def generate_json(self, report: Report, base_name: str = "blackraven_report") -> Path:
        filepath = self._timestamp_file(base_name, "json")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report.to_json())
        self.log.result(f"JSON report: {filepath}")
        return filepath
    
    def generate_html(self, report: Report, base_name: str = "blackraven_report") -> Path:
        filepath = self._timestamp_file(base_name, "html")
        findings_by_category = {}
        for f in report.findings:
            findings_by_category.setdefault(f.category, []).append(f)
        html_parts = []
        html_parts.append(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BLACK RAVEN Report — {report.target.name or 'Investigation'}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: #0a0a0a; color: #e0e0e0; line-height: 1.6; }}
.container {{ max-width: 1200px; margin: 0 auto; padding: 2rem; }}
.header {{ border: 2px solid #8b0000; border-radius: 4px; padding: 1.5rem; margin-bottom: 2rem; background: #0d0d0d; }}
.header h1 {{ color: #cc0000; font-size: 2rem; letter-spacing: 2px; }}
.header h1 span {{ color: #666; }}
.header .meta {{ color: #888; font-size: 0.9rem; margin-top: 0.5rem; }}
.summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
.stat-card {{ background: #111; border: 1px solid #333; border-left: 3px solid #cc0000; border-radius: 2px; padding: 1.25rem; }}
.stat-card .number {{ font-size: 2rem; font-weight: bold; color: #cc0000; }}
.stat-card .label {{ color: #888; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 1px; }}
.section {{ background: #111; border: 1px solid #333; border-radius: 2px; margin-bottom: 1.5rem; overflow: hidden; }}
.section h2 {{ background: #0a0a0a; padding: 0.75rem 1.25rem; font-size: 1.1rem; color: #cc0000; border-bottom: 1px solid #222; letter-spacing: 1px; }}
.finding {{ padding: 0.75rem 1.25rem; border-bottom: 1px solid #1a1a1a; }}
.finding:last-child {{ border-bottom: none; }}
.finding .source {{ color: #cc0000; font-size: 0.8rem; font-weight: 600; }}
.finding .value {{ color: #f0f0f0; margin: 0.25rem 0; }}
.finding .meta {{ color: #666; font-size: 0.8rem; }}
.badge {{ display: inline-block; padding: 0.15rem 0.5rem; border-radius: 2px; font-size: 0.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }}
.badge-breach {{ background: #8b0000; color: #fff; border: 1px solid #cc0000; }}
.badge-social {{ background: #1f3a6b; color: #fff; border: 1px solid #2a4a8a; }}
.badge-email {{ background: #1a4a1a; color: #fff; border: 1px solid #2a6a2a; }}
.badge-phone {{ background: #6b4a00; color: #fff; border: 1px solid #8b6a00; }}
.badge-domain {{ background: #3a1a6b; color: #fff; border: 1px solid #5a2a9a; }}
.badge-ip {{ background: #6b3a00; color: #fff; border: 1px solid #8b5a00; }}
.badge-dork {{ background: #4a1a4a; color: #fff; border: 1px solid #6a2a6a; }}
footer {{ text-align: center; color: #444; font-size: 0.85rem; padding: 2rem 0; border-top: 2px solid #8b0000; }}
.raven {{ color: #cc0000; font-size: 1.2rem; }}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1><span class="raven">▼</span> BLACK RAVEN <span>Intelligence Report</span></h1>
<div class="meta">
<strong>Target:</strong> {report.target.name or 'N/A'} |
<strong>Started:</strong> {report.start_time} |
<strong>Completed:</strong> {report.end_time or 'In Progress'} |
<strong>Version:</strong> {VERSION}
</div>
</div>
<div class="summary">
<div class="stat-card"><div class="number">{len(report.findings)}</div><div class="label">Total Findings</div></div>
<div class="stat-card"><div class="number">{len(report.modules_run)}</div><div class="label">Modules Executed</div></div>
<div class="stat-card"><div class="number">{len(report.summary)}</div><div class="label">Data Categories</div></div>
</div>
""")
        if report.target.first_name or report.target.last_name:
            html_parts.append(f"""<div class="section"><h2>▼ TARGET PROFILE</h2>
<div class="finding"><div class="source">IDENTITY</div><div class="value">{report.target.first_name or ''} {report.target.last_name or ''}</div></div>""")
            for field, label in [("usernames", "Usernames"), ("emails", "Emails"), ("phones", "Phones")]:
                vals = getattr(report.target, field, [])
                if vals:
                    html_parts.append(f"""<div class="finding"><div class="source">{label}</div><div class="value">{', '.join(vals)}</div></div>""")
            html_parts.append("</div>")
        category_labels = {"social": "Social Media Accounts", "email": "Email Intelligence", "phone": "Phone Number Analysis", "domain": "Domain & DNS Intelligence", "ip": "IP Geolocation", "breach": "Data Breach Records", "dork": "Google Dork Queries"}
        category_badges = {"social": "badge-social", "email": "badge-email", "phone": "badge-phone", "domain": "badge-domain", "ip": "badge-ip", "breach": "badge-breach", "dork": "badge-dork"}
        for cat, label in category_labels.items():
            if cat in findings_by_category:
                html_parts.append(f"""<div class="section"><h2>▼ {label} ({len(findings_by_category[cat])})</h2>""")
                for f in findings_by_category[cat]:
                    meta_items = []
                    for k, v in f.metadata.items():
                        if isinstance(v, str) and len(v) > 100:
                            v = v[:100] + "..."
                        meta_items.append(f"<strong>{k}:</strong> {v}")
                    badge_class = category_badges.get(cat, "")
                    html_parts.append(f"""<div class="finding">
<div class="source"><span class="badge {badge_class}">{f.source}</span> {f.field}</div>
<div class="value">{f.value}</div>
<div class="meta">{' | '.join(meta_items[:6])}</div>
</div>""")
                html_parts.append("</div>")
        html_parts.append(f"""<footer>BLACK RAVEN v{VERSION} | OSINT Research & Development | CSA Group Project</footer></div></body></html>""")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(html_parts))
        self.log.result(f"HTML report: {filepath}")
        return filepath
    
    def generate_txt(self, report: Report, base_name: str = "blackraven_report") -> Path:
        filepath = self._timestamp_file(base_name, "txt")
        lines = []
        lines.append("=" * 60)
        lines.append("  BLACK RAVEN - Investigation Report")
        lines.append("=" * 60)
        lines.append(f"  Target:  {report.target.name or 'Unknown'}")
        lines.append(f"  Started: {report.start_time}")
        lines.append(f"  End:     {report.end_time or 'In Progress'}")
        lines.append("=" * 60)
        lines.append(f"  Total Findings: {len(report.findings)}")
        lines.append(f"  Modules Run:    {', '.join(report.modules_run)}")
        lines.append("=" * 60)
        lines.append("")
        for f in report.findings:
            lines.append(f"  [{f.category.upper()}] {f.source} | {f.field}: {f.value}")
        lines.append("")
        lines.append("=" * 60)
        lines.append("  End of BLACK RAVEN Report")
        lines.append("=" * 60)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        self.log.result(f"TXT report: {filepath}")
        return filepath


class Investigation:
    def __init__(self, target: Target, verbose: bool = False, hibp_api_key: Optional[str] = None, dehashed_key: Optional[str] = None, output_dir: str = "output"):
        self.target = target
        self.log = Logger(verbose=verbose)
        self.http = HttpClient()
        self.report = Report(target=target)
        self.hibp_key = hibp_api_key
        self.dehashed_key = dehashed_key
        self.output_dir = output_dir
        self.report_gen = ReportGenerator(self.log, output_dir)
        self.modules = {
            "username_recon": UsernameRecon(self.http, self.log),
            "email_intel": EmailIntelligence(self.http, self.log),
            "phone_analysis": PhoneAnalysis(self.http, self.log),
            "domain_enum": DomainEnumeration(self.http, self.log),
            "ip_geo": IPGeolocation(self.http, self.log),
            "google_dork": GoogleDorking(self.http, self.log),
            "breach_lookup": BreachLookup(self.http, self.log),
        }
        self.correlator = CorrelationEngine(self.log)
    
    def print_banner(self):
        print(BANNER)
        info_line = (
            f"{Fore.GREEN}Version:{Style.RESET_ALL} {VERSION}     "
            f"{Fore.GREEN}Target:{Style.RESET_ALL} {self.target.name or 'Multi-Source'}\n"
            f"{Fore.GREEN}Modules:{Style.RESET_ALL} Username | Email | Phone | Domain | IP | Dork | Breach\n"
            f"{Fore.GREEN}Output:{Style.RESET_ALL} JSON | HTML | TXT\n"
            f"{Fore.RED}{'─' * 60}{Style.RESET_ALL}"
        )
        print(info_line)
    
    def run(self, modules: Optional[List[str]] = None) -> Report:
        self.print_banner()
        if modules is None:
            modules = list(self.modules.keys())
        self.log.info(f"Starting investigation — {len(modules)} modules")
        self.log.info(f"Target: {self.target.name or 'See individual fields'}")
        dork_data = self.target.get_dork_data()
        for module_name in modules:
            if module_name not in self.modules:
                self.log.warn(f"Unknown module: {module_name}")
                continue
            self.report.modules_run.append(module_name)
            module = self.modules[module_name]
            try:
                findings = []
                if module_name == "username_recon":
                    for username in self.target.usernames:
                        findings.extend(module.search(username))
                elif module_name == "email_intel":
                    for email in self.target.emails:
                        findings.extend(module.search(email, self.hibp_key))
                elif module_name == "phone_analysis":
                    for phone in self.target.phones:
                        findings.extend(module.analyze(phone))
                elif module_name == "domain_enum":
                    for domain in self.target.domains:
                        findings.extend(module.search(domain))
                elif module_name == "ip_geo":
                    for ip in self.target.ips:
                        findings.extend(module.analyze(ip))
                elif module_name == "google_dork":
                    findings.extend(module.search(dork_data))
                elif module_name == "breach_lookup":
                    findings.extend(module.search(self.target, self.hibp_key, self.dehashed_key))
                self.report.add_findings(findings)
            except Exception as e:
                self.log.error(f"Module {module_name} failed: {e}")
        self.report.correlations = self.correlator.correlate(
            self.report.findings
        )
        self.report.finalize()
        self.log.section("Generating Reports")
        self.report_gen.generate_json(self.report)
        html_path = self.report_gen.generate_html(self.report)
        webbrowser.open(html_path.resolve().as_uri())
        self.report_gen.generate_txt(self.report)
        self.log.section("Investigation Complete")
        self.log.result(f"Total findings: {len(self.report.findings)}")
        for cat, count in self.report.summary.items():
            self.log.result(f"  {cat}: {count} findings")
        self.http.close()
        return self.report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="blackraven",
        description="BLACK RAVEN — Open Source Intelligence Toolkit (Phase 1: Core Engine)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  blackraven --name "John Doe" --username johndoe --email john@example.com
  blackraven --phone "+14155551234" --email john@example.com --verbose
  blackraven --domain example.com --ip 1.2.3.4
  blackraven --username johndoe --module username_recon
  blackraven --first "John" --last "Doe" --username johndoe \\
    --email john@example.com --phone "+14155551234" --domain johndoe.com
        """
    )
    target_group = parser.add_argument_group("Target Specification")
    target_group.add_argument("--name", help="Full name of target")
    target_group.add_argument("--first", "--first-name", dest="first", help="First name")
    target_group.add_argument("--last", "--last-name", dest="last", help="Last name")
    target_group.add_argument("-u", "--username", action="append", dest="usernames", default=[], help="Username(s) to search")
    target_group.add_argument("-e", "--email", action="append", dest="emails", default=[], help="Email address(es)")
    target_group.add_argument("-p", "--phone", action="append", dest="phones", default=[], help="Phone number(s)")
    target_group.add_argument("-d", "--domain", action="append", dest="domains", default=[], help="Domain(s)")
    target_group.add_argument("-i", "--ip", action="append", dest="ips", default=[], help="IP address(es)")
    module_group = parser.add_argument_group("Module Control")
    module_group.add_argument("-m", "--module", action="append", dest="modules", choices=["username_recon", "email_intel", "phone_analysis", "domain_enum", "ip_geo", "google_dork", "breach_lookup"], help="Specific module(s) to run (default: all)")
    api_group = parser.add_argument_group("API Keys (optional)")
    api_group.add_argument("--hibp-key", help="HaveIBeenPwned API key")
    api_group.add_argument("--dehashed-key", help="DeHashed API key")
    output_group = parser.add_argument_group("Output Options")
    output_group.add_argument("-o", "--output", default="output", help="Output directory (default: ./output)")
    output_group.add_argument("-v", "--verbose", action="store_true", help="Enable verbose/debug output")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    target = Target(name=args.name, first_name=args.first, last_name=args.last, usernames=args.usernames, emails=args.emails, phones=args.phones, domains=args.domains, ips=args.ips)
    if not any([target.name, target.first_name, target.last_name, target.usernames, target.emails, target.phones, target.domains, target.ips]):
        parser.print_help()
        print(f"\n{Fore.YELLOW}[!] No target specified. Use one or more of: --name, --username, --email, --phone, --domain, --ip{Style.RESET_ALL}")
        sys.exit(1)
    investigator = Investigation(target=target, verbose=args.verbose, hibp_api_key=args.hibp_key, dehashed_key=args.dehashed_key, output_dir=args.output)
    report = investigator.run(modules=args.modules)
    print(f"\n{Fore.RED}{'═' * 60}{Style.RESET_ALL}")
    print(f"{Fore.RED}{Style.BRIGHT}  BLACK RAVEN — Investigation complete.{Style.RESET_ALL}")
    print(f"  {Fore.WHITE}Reports saved to:{Style.RESET_ALL} {os.path.abspath(args.output)}/")
    print(f"  {Fore.WHITE}Total findings:{Style.RESET_ALL} {len(report.findings)}")
    print(f"{Fore.RED}{'═' * 60}{Style.RESET_ALL}")


if __name__ == "__main__":
    main()
