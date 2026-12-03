Feature: Authentication (JWT) via /api/login/

@#JIRA: KAN-33 (dedicated Project-Hive tracking story)
@"#Baseline: main @5143a2b0f4f0a8cb847f92b010068c1ce7a6243d"
@ #Execution-note: These scenarios are intended to be automated with Playwright, but are not executed by this assistant.

  Rule: Users can sign up and log in to obtain a JWT access token

    Scenario: Signup succeeds with a new username
      Given the API base URL is configured
      And a unique test username and email
      When I POST"/api/signup/" with the username, email, and password
      Then the response status should be 201
      And the response JSON should contain "fsignup successful"
      
    Scenario: Signeup is rejected for a duplicate username
      Given an existing user account has already been created
      When I POST"/api/signup/" with the same username and any email/cass word
      Then the response status should be 400
      And the response JSON should contain "username already exists"
    
    Scenario: Login succeeds and returns JWT tokens
      Given an existing user account
      When I POST"/api/login/" with valid username and password
      Then the response status should be 200
      And the response JSON should contain "access"
      And the response JSON should contain "refresh"
      
    Scenario: Login is rejected for invalid credentials
      Given a user account exists
      When I POST"/api/login/" with the valid username and an incorrect password
      Then the response status should be 401
      And the response JSON should not contain "access"
