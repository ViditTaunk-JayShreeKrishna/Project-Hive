Feature: Generate project details via Gemini (/api/generate-project-details/)

@ #JIRA: KAN-33
@#Baseline: main @5143a2b0f4f0a8cb847f92b010068c1ce7a6243d

Rule: Project details requires a title and returns a text description

  Scenario: Request without title is rejected
    When I POST"/api/generate-project-details/" with:
      | title |                |
      | skills | ["Python"] |
    Then the response status should be 400
    And the response JSON should contain "Project title is required"

  Scenario: Request with title returns id, title, and description
    When I POST"/api/generate-project-details/" with:
      | title  | "Test Project Title" |
      | skills | ["Python", "Django"]   |
    Then the response status should be 200
    And the response JSON should contain "id"
    And the response JSON should contain "title"
    And the response JSON should contain "description"
    And the response JSON "description" should be a non-empty string
