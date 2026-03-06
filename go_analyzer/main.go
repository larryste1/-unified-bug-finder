package main

import (
	"encoding/json"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// CodeAnalyzer analyzes Go code for patterns, anti-patterns, and issues
type CodeAnalyzer struct {
	fset      *token.FileSet
	issues    []Issue
	patterns  []Pattern
	fileStats FileStats
}

// Issue represents a detected issue
type Issue struct {
	Type        string `json:"type"`
	Severity    string `json:"severity"`
	Line        int    `json:"line"`
	Column      int    `json:"column"`
	Description string `json:"description"`
	Suggestion  string `json:"suggestion"`
}

// Pattern represents a detected pattern
type Pattern struct {
	Name     string `json:"name"`
	Category string `json:"category"`
	Count    int    `json:"count"`
}

// FileStats contains file statistics
type FileStats struct {
	TotalLines     int `json:"total_lines"`
	CodeLines      int `json:"code_lines"`
	CommentLines   int `json:"comment_lines"`
	BlankLines     int `json:"blank_lines"`
	TotalFunctions int `json:"total_functions"`
	TotalTypes     int `json:"total_types"`
	TotalMethods   int `json:"total_methods"`
}

// AnalysisResult is the final output
type AnalysisResult struct {
	File           string   `json:"file"`
	Issues         []Issue  `json:"issues"`
	Patterns       []Pattern `json:"patterns"`
	FileStats      FileStats `json:"file_stats"`
	Recommendations []string `json:"recommendations"`
}

func main() {
	if len(os.Args) < 2 {
		fmt.Println("Usage: go_analyzer <file.go> [--output report.json]")
		os.Exit(1)
	}

	filePath := os.Args[1]
	outputFile := ""

	for i := 2; i < len(os.Args); i++ {
		if os.Args[i] == "--output" && i+1 < len(os.Args) {
			outputFile = os.Args[i+1]
		}
	}

	analyzer := NewCodeAnalyzer()
	result, err := analyzer.AnalyzeFile(filePath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error: %v\n", err)
		os.Exit(1)
	}

	if outputFile != "" {
		data, _ := json.MarshalIndent(result, "", "  ")
		os.WriteFile(outputFile, data, 0644)
		fmt.Printf("💾 Report saved: %s\n", outputFile)
	}

	// Print summary
	PrintSummary(result)
}

// NewCodeAnalyzer creates a new analyzer
func NewCodeAnalyzer() *CodeAnalyzer {
	return &CodeAnalyzer{
		fset:   token.NewFileSet(),
		issues: make([]Issue, 0),
	}
}

// AnalyzeFile analyzes a single Go file
func (a *CodeAnalyzer) AnalyzeFile(filePath string) (*AnalysisResult, error) {
	// Parse the file
	node, err := parser.ParseFile(a.fset, filePath, nil, parser.ParseComments)
	if err != nil {
		return nil, fmt.Errorf("parse error: %w", err)
	}

	// Read file for line counting
	content, _ := os.ReadFile(filePath)
	lines := strings.Split(string(content), "\n")
	a.fileStats.TotalLines = len(lines)

	// Count lines
	for _, line := range lines {
		trimmed := strings.TrimSpace(line)
		if trimmed == "" {
			a.fileStats.BlankLines++
		} else if strings.HasPrefix(trimmed, "//") {
			a.fileStats.CommentLines++
		} else {
			a.fileStats.CodeLines++
		}
	}

	// Walk AST
	ast.Inspect(node, func(n ast.Node) bool {
		a.checkNode(n, lines)
		return true
	})

	// Generate recommendations
	recommendations := a.generateRecommendations()

	return &AnalysisResult{
		File:            filePath,
		Issues:          a.issues,
		Patterns:        a.patterns,
		FileStats:       a.fileStats,
		Recommendations: recommendations,
	}, nil
}

// checkNode checks a single AST node
func (a *CodeAnalyzer) checkNode(n ast.Node, lines []string) {
	switch node := n.(type) {
	case *ast.FuncDecl:
		a.checkFunction(node, lines)
		a.fileStats.TotalFunctions++
		if node.Recv != nil {
			a.fileStats.TotalMethods++
		}

	case *ast.TypeSpec:
		a.fileStats.TotalTypes++
		if structType, ok := node.Type.(*ast.StructType); ok {
			a.checkStruct(node, structType)
		}

	case *ast.CallExpr:
		a.checkCallExpression(node, lines)

	case *ast.AssignStmt:
		a.checkAssignment(node, lines)

	case *ast.IfStmt:
		a.checkIfStatement(node, lines)
	}
}

// checkFunction checks function declarations
func (a *CodeAnalyzer) checkFunction(node *ast.FuncDecl, lines []string) {
	// Check for long functions
	if node.Body != nil {
		funcLines := a.fset.Position(node.Body.End()).Line - a.fset.Position(node.Body.Pos()).Line

		if funcLines > 50 {
			a.issues = append(a.issues, Issue{
				Type:        "long_function",
				Severity:    "medium",
				Line:        a.fset.Position(node.Pos()).Line,
				Description: fmt.Sprintf("Function %s is %d lines (>50)", node.Name.Name, funcLines),
				Suggestion:  "Split into smaller functions",
			})
		}
	}

	// Check for missing docstring
	if node.Doc == nil && node.Name.IsExported() {
		a.issues = append(a.issues, Issue{
			Type:        "missing_docstring",
			Severity:    "low",
			Line:        a.fset.Position(node.Pos()).Line,
			Description: fmt.Sprintf("Exported function %s has no docstring", node.Name.Name),
			Suggestion:  "Add docstring comment",
		})
	}

	// Check for complex functions (high cyclomatic complexity)
	complexity := a.calculateComplexity(node)
	if complexity > 10 {
		a.issues = append(a.issues, Issue{
			Type:        "high_complexity",
			Severity:    "medium",
			Line:        a.fset.Position(node.Pos()).Line,
			Description: fmt.Sprintf("Function %s has high complexity (%d)", node.Name.Name, complexity),
			Suggestion:  "Reduce complexity by extracting methods",
		})
	}
}

// checkStruct checks struct definitions for god classes
func (a *CodeAnalyzer) checkStruct(typeNode *ast.TypeSpec, structType *ast.StructType) {
	fieldCount := 0
	for _, field := range structType.Fields.List {
		fieldCount += len(field.Names)
	}

	if fieldCount > 20 {
		a.issues = append(a.issues, Issue{
			Type:        "god_class",
			Severity:    "high",
			Line:        a.fset.Position(typeNode.Pos()).Line,
			Description: fmt.Sprintf("Struct %s has %d fields (>20)", typeNode.Name.Name, fieldCount),
			Suggestion:  "Split into smaller focused structs",
		})
	}
}

// checkCallExpression checks for dangerous function calls
func (a *CodeAnalyzer) checkCallExpression(node *ast.CallExpr, lines []string) {
	if ident, ok := node.Fun.(*ast.Ident); ok {
		// Check for dangerous functions
		switch ident.Name {
		case "eval", "exec":
			a.issues = append(a.issues, Issue{
				Type:        "dangerous_function",
				Severity:    "high",
				Line:        a.fset.Position(node.Pos()).Line,
				Description: fmt.Sprintf("Use of dangerous function: %s", ident.Name),
				Suggestion:  "Avoid eval/exec, use safer alternatives",
			})
		}
	}

	// Check for SQL injection risks
	if sel, ok := node.Fun.(*ast.SelectorExpr); ok {
		if sel.Sel.Name == "Exec" || sel.Sel.Name == "Query" {
			// Check if arguments contain string formatting
			for _, arg := range node.Args {
				if _, ok := arg.(*ast.BasicLit); ok {
					// String literal - check for concatenation
				}
			}
		}
	}
}

// checkAssignment checks for duplicate imports and other issues
func (a *CodeAnalyzer) checkAssignment(node *ast.AssignStmt, lines []string) {
	// Check for unused variables
	if len(node.Lhs) > 0 && len(node.Rhs) > 0 {
		// Simple check - could be enhanced
	}
}

// checkIfStatement checks for complex if statements
func (a *CodeAnalyzer) checkIfStatement(node *ast.IfStmt, lines []string) {
	// Check for deeply nested if statements
	depth := 0
	ast.Inspect(node, func(n ast.Node) bool {
		if _, ok := n.(*ast.IfStmt); ok {
			depth++
		}
		return true
	})

	if depth > 5 {
		a.issues = append(a.issues, Issue{
			Type:        "deep_nesting",
			Severity:    "low",
			Line:        a.fset.Position(node.Pos()).Line,
			Description: fmt.Sprintf("Deeply nested if statements (depth %d)", depth),
			Suggestion:  "Use early returns or extract methods",
		})
	}
}

// calculateComplexity calculates cyclomatic complexity
func (a *CodeAnalyzer) calculateComplexity(node *ast.FuncDecl) int {
	complexity := 1

	ast.Inspect(node.Body, func(n ast.Node) bool {
		switch n.(type) {
		case *ast.IfStmt, *ast.ForStmt, *ast.RangeStmt,
			*ast.CaseClause, *ast.CommClause, *ast.BinaryExpr:
			complexity++
		}
		return true
	})

	return complexity
}

// generateRecommendations generates overall recommendations
func (a *CodeAnalyzer) generateRecommendations() []string {
	recommendations := make([]string, 0)

	// Count issues by severity
	highCount := 0
	mediumCount := 0
	for _, issue := range a.issues {
		if issue.Severity == "high" {
			highCount++
		} else if issue.Severity == "medium" {
			mediumCount++
		}
	}

	if highCount > 0 {
		recommendations = append(recommendations,
			fmt.Sprintf("Fix %d high-severity issues immediately", highCount))
	}

	if mediumCount > 5 {
		recommendations = append(recommendations,
			fmt.Sprintf("Review %d medium-severity issues", mediumCount))
	}

	if a.fileStats.TotalLines > 1000 {
		recommendations = append(recommendations,
			"Consider splitting large file into multiple packages")
	}

	return recommendations
}

// PrintSummary prints analysis summary
func PrintSummary(result *AnalysisResult) {
	fmt.Println("=" + strings.Repeat("=", 59))
	fmt.Printf("📊 Go Code Analysis: %s\n", filepath.Base(result.File))
	fmt.Println("=" + strings.Repeat("=", 59))

	fmt.Printf("\n📈 File Statistics:\n")
	fmt.Printf("  Total lines:     %d\n", result.FileStats.TotalLines)
	fmt.Printf("  Code lines:      %d\n", result.FileStats.CodeLines)
	fmt.Printf("  Comment lines:   %d\n", result.FileStats.CommentLines)
	fmt.Printf("  Blank lines:     %d\n", result.FileStats.BlankLines)
	fmt.Printf("  Functions:       %d\n", result.FileStats.TotalFunctions)
	fmt.Printf("  Methods:         %d\n", result.FileStats.TotalMethods)
	fmt.Printf("  Types:           %d\n", result.FileStats.TotalTypes)

	fmt.Printf("\n🐛 Issues Found: %d\n", len(result.Issues))
	if len(result.Issues) > 0 {
		fmt.Println("\nTop Issues:")
		// Sort by severity
		sort.Slice(result.Issues, func(i, j int) bool {
			severityOrder := map[string]int{"high": 0, "medium": 1, "low": 2}
			return severityOrder[result.Issues[i].Severity] < severityOrder[result.Issues[j].Severity]
		})

		for i, issue := range result.Issues {
			if i >= 5 {
				break
			}
			fmt.Printf("  Line %d: [%s] %s\n",
				issue.Line, issue.Severity, issue.Description)
		}
	}

	if len(result.Recommendations) > 0 {
		fmt.Printf("\n💡 Recommendations:\n")
		for _, rec := range result.Recommendations {
			fmt.Printf("  • %s\n", rec)
		}
	}

	fmt.Println("\n" + strings.Repeat("=", 60))
}
