Feature: Password reset (placeholder flow on main)

@ #JIRA: KAN-33
@#Baseline: main @5143a2b0f4f0a8cb847f92b010068c1ce7a6243d

Note: On main, the backend implements a basic /api/reset_password/ endpoint that sends a dummy email message and does not issue real tokens. Scenarios here verify the current behavior and do not assume token-based reset.

Rule: Users can request a password reset link by email

  Scenario: Reset request returns success for a known email
    Given an existing user account with an email address
    When I POST"/api/reset_password/" with that email
    Then the response status should be 200
    And the response JSON should contain "Reset link sent"

  Scenario: Reset request is rejected for an unknown email
    Given no user exists with the given email
    When I POST"/api/reset_password/" with that email
    Then the response status should be 404
    And the response JSON should contain "User not found"

  Scenario: Reset request is rejected when email is missing
    When I POST"/api/reset_password/" without an email
    Then the response status should be 400
    And the response JSON should contain "Email is required"
