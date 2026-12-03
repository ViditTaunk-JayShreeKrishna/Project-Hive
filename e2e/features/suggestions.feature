Feature: Ai-suggested project ideas (authenticated /api/suggest/)

@ #JIRA: KAN-33
@#Baseline: main @5143a2b0f4f0a8cb847f92b010068c1ce7a6243d

Rule: Suggestions require a valid Bearer token

  Scenario: Unauthenticated request is rejected
    Given I do not have a valid access token
    When I POST"/api/suggest/" with any skills, interests, and difficulty
    Then the response status should be 401
    And the response JSON should not contain "projects"

  Scenario: Authenticated request returns a list of projects
    Given I am authenticated with a valid access token
    When I POST"/api/suggest/" with:
      | skills     | ["Python", "ReactJS"]              |
      | interests | ["Web Development", "AI Ethics"] |
      | difficulty | Medium                          |
    Then the response status should be 200
    And the response JSON should contain "projects"
    And the response JSON "projects" should be an array
    And the response JSON "projects" should have 5 elements

  Scenario: Boundary - empty skills/interests still returns response structure
    Given I am authenticated with a valid access token
    When I POST"/api/suggest/" with:
      | skills     | []      |
      | interests | []      |
      | difficulty | Medium |
    Then the response status should be 200
    And the response JSON should contain "projects"
