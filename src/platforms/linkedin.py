"""
LinkedIn platform handler.
Navigates to invitation manager page to withdraw pending connection requests.
"""

from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page

from .base import Platform, PlatformConfig


class LinkedInPlatform(Platform):

    def get_targets(self) -> List[str]:
        return []

    def login_url(self) -> str:
        return "https://www.linkedin.com/login/"

    def profile_url(self, target: str) -> str:
        return "https://www.linkedin.com/mynetwork/invitation-manager/sent/"

    def cancel_request(self, page: "Page") -> int:
        cancelled = 0

        while True:
            # Wait a bit for content to load
            page.wait_for_timeout(2000)

            # Scroll to load more content
            page.mouse.wheel(0, 3000)
            page.wait_for_timeout(2000)

            # Look for withdraw buttons - updated selector based on HTML inspection
            withdraw_buttons = page.locator(
                "a[aria-label^='Withdraw invitation sent to']"
            )

            # Debug: print count of withdraw buttons found
            button_count = withdraw_buttons.count()
            print(f"[DEBUG] Found {button_count} withdraw buttons")

            if button_count == 0:
                # No more buttons to process
                break

            # Process the first button
            btn = withdraw_buttons.first

            try:
                print("[DEBUG] Clicking withdraw button")
                btn.click()

                # Wait for confirmation dialog to appear - increased timeout
                page.wait_for_timeout(5000)

                # Look for the confirm button in the dialog - more specific selectors
                confirm_button = page.locator(
                    "button:has-text('Withdraw'), button:has-text('Confirm'), "
                    "button:has-text('Yes'), div[role='button']:has-text('Withdraw')"
                ).first

                # Verify the confirm button exists and is visible
                if confirm_button.count() > 0:
                    print("[DEBUG] Confirm button found, clicking...")
                    confirm_button.click()
                    page.wait_for_timeout(5000)  # Wait for action to complete
                    cancelled += 1
                    print(f"[+] Successfully cancelled: {cancelled}")
                else:
                    print("[!] Confirm button not found after clicking withdraw")
                    # Try to recover by going back or refreshing
                    page.go_back()
                    page.wait_for_timeout(3000)

            except Exception as e:
                print(f"[ERROR] Failed to process withdrawal: {e}")
                # Take screenshot for debugging
                page.screenshot(path="linkedin_error.png")
                break

        return cancelled

    def process_all(self, page: "Page") -> dict:
        url = "https://www.linkedin.com/mynetwork/invitation-manager/sent/"

        print(f"[*] Navigating to {url}")

        try:
            # Navigate to the page with a longer timeout
            page.goto(url, wait_until="domcontentloaded", timeout=120000)
            
            # Wait for initial load
            page.wait_for_timeout(5000)
            
            # Wait for specific elements to appear instead of networkidle
            # Wait for the main content to load
            try:
                page.wait_for_selector("text=Manage invitations", timeout=30000)
                print("[DEBUG] Found 'Manage invitations' text")
            except:
                print("[WARNING] 'Manage invitations' text not found, continuing anyway")
            
            # Additional wait for dynamic content
            page.wait_for_timeout(5000)

            # Scroll to load all invitations (LinkedIn lazy loads content)
            print("[*] Scrolling to load all invitations...")
            for i in range(10):  # Increased scroll attempts
                page.mouse.wheel(0, 8000)
                page.wait_for_timeout(3000)

            # DEBUG: Check final state
            print(f"[DEBUG] Final URL: {page.url}")
            page.screenshot(path="linkedin_after_nav.png")

            # Check for login redirect or checkpoint
            if "login" in page.url:
                print("[!] Redirected to login page")
                return {"total": 0, "cancelled": 0, "failed": 0, "skipped": 0}

            if "checkpoint" in page.url or "challenge" in page.url or "authwall" in page.url:
                print("[!] LinkedIn checkpoint/challenge/authwall detected")
                return {"total": 0, "cancelled": 0, "failed": 0, "skipped": 0}

            # Process the cancellations
            stats = {"total": 0, "cancelled": 0, "failed": 0, "skipped": 0}
            cancelled = self.cancel_request(page)
            
            stats["cancelled"] = cancelled
            stats["total"] = cancelled  # In this context, total equals cancelled
            
            print(f"[*] Completed. Cancelled {cancelled} invitations.")
            return stats

        except Exception as e:
            print(f"[ERROR] Failed to process LinkedIn invitations: {e}")
            page.screenshot(path="linkedin_process_error.png")
            return {"total": 0, "cancelled": 0, "failed": 1, "skipped": 0}
