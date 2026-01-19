/**
 * Jira Bugs Extractor Script
 * This script connects to Jira API and extracts bug information
 */

const https = require('https');

class JiraBugsExtractor {
    constructor(config) {
        this.baseUrl = config.baseUrl; // e.g., 'https://yourcompany.atlassian.net'
        this.email = config.email;
        this.apiToken = config.apiToken;
        this.projectKey = config.projectKey;
    }

    // Create basic auth header
    getAuthHeader() {
        const auth = Buffer.from(`${this.email}:${this.apiToken}`).toString('base64');
        return `Basic ${auth}`;
    }

    // Search for bugs using JQL
    async searchBugs(jql = '') {
        const defaultJQL = `project = ${this.projectKey} AND issuetype = Bug ORDER BY created DESC`;
        const searchJQL = jql || defaultJQL;
        
        const url = `${this.baseUrl}/rest/api/3/search?jql=${encodeURIComponent(searchJQL)}&fields=key,summary,status,priority,assignee,created,updated,description`;
        
        return new Promise((resolve, reject) => {
            const options = {
                method: 'GET',
                headers: {
                    'Authorization': this.getAuthHeader(),
                    'Accept': 'application/json',
                    'Content-Type': 'application/json'
                }
            };

            const req = https.request(url, options, (res) => {
                let data = '';
                res.on('data', chunk => data += chunk);
                res.on('end', () => {
                    try {
                        const response = JSON.parse(data);
                        resolve(response);
                    } catch (error) {
                        reject(error);
                    }
                });
            });

            req.on('error', reject);
            req.end();
        });
    }

    // Format bugs for display
    formatBugs(bugsResponse) {
        if (!bugsResponse.issues) {
            return { total: 0, bugs: [] };
        }

        const bugs = bugsResponse.issues.map(issue => ({
            key: issue.key,
            summary: issue.fields.summary,
            status: issue.fields.status.name,
            priority: issue.fields.priority ? issue.fields.priority.name : 'None',
            assignee: issue.fields.assignee ? issue.fields.assignee.displayName : 'Unassigned',
            created: new Date(issue.fields.created).toLocaleDateString(),
            updated: new Date(issue.fields.updated).toLocaleDateString(),
            description: issue.fields.description ? 
                (issue.fields.description.content ? 
                    issue.fields.description.content[0]?.content[0]?.text?.substring(0, 100) + '...' 
                    : 'No description') 
                : 'No description',
            url: `${this.baseUrl}/browse/${issue.key}`
        }));

        return {
            total: bugsResponse.total,
            bugs: bugs
        };
    }

    // Get bugs by different criteria
    async getBugsByStatus(status = 'Open') {
        const jql = `project = ${this.projectKey} AND issuetype = Bug AND status = "${status}" ORDER BY created DESC`;
        const response = await this.searchBugs(jql);
        return this.formatBugs(response);
    }

    async getBugsByPriority(priority = 'High') {
        const jql = `project = ${this.projectKey} AND issuetype = Bug AND priority = "${priority}" ORDER BY created DESC`;
        const response = await this.searchBugs(jql);
        return this.formatBugs(response);
    }

    async getBugsByAssignee(assignee = 'currentUser()') {
        const jql = `project = ${this.projectKey} AND issuetype = Bug AND assignee = ${assignee} ORDER BY created DESC`;
        const response = await this.searchBugs(jql);
        return this.formatBugs(response);
    }

    async getRecentBugs(days = 7) {
        const jql = `project = ${this.projectKey} AND issuetype = Bug AND created >= -${days}d ORDER BY created DESC`;
        const response = await this.searchBugs(jql);
        return this.formatBugs(response);
    }

    // Generate bugs report
    async generateBugsReport() {
        try {
            console.log('Fetching Jira bugs...\n');

            // Get all bugs
            const allBugs = await this.searchBugs();
            const formattedBugs = this.formatBugs(allBugs);

            // Get bugs by status
            const openBugs = await this.getBugsByStatus('Open');
            const inProgressBugs = await this.getBugsByStatus('In Progress');
            const closedBugs = await this.getBugsByStatus('Closed');

            // Get high priority bugs
            const highPriorityBugs = await this.getBugsByPriority('High');
            const criticalBugs = await this.getBugsByPriority('Critical');

            // Get recent bugs
            const recentBugs = await getRecentBugs(7);

            const report = {
                summary: {
                    totalBugs: formattedBugs.total,
                    openBugs: openBugs.total,
                    inProgressBugs: inProgressBugs.total,
                    closedBugs: closedBugs.total,
                    highPriorityBugs: highPriorityBugs.total,
                    criticalBugs: criticalBugs.total,
                    recentBugs: recentBugs.total
                },
                details: {
                    allBugs: formattedBugs.bugs,
                    openBugs: openBugs.bugs,
                    highPriorityBugs: highPriorityBugs.bugs,
                    recentBugs: recentBugs.bugs
                },
                generatedAt: new Date().toISOString()
            };

            return report;

        } catch (error) {
            console.error('Error fetching bugs:', error);
            throw error;
        }
    }
}

// Usage example
async function main() {
    const config = {
        baseUrl: 'https://yourcompany.atlassian.net', // Replace with your Jira URL
        email: 'your.email@company.com', // Replace with your email
        apiToken: 'your-api-token', // Replace with your API token
        projectKey: 'PROJ' // Replace with your project key
    };

    const jiraExtractor = new JiraBugsExtractor(config);
    
    try {
        const report = await jiraExtractor.generateBugsReport();
        
        console.log('=== JIRA BUGS REPORT ===\n');
        console.log(`Total Bugs: ${report.summary.totalBugs}`);
        console.log(`Open Bugs: ${report.summary.openBugs}`);
        console.log(`In Progress: ${report.summary.inProgressBugs}`);
        console.log(`Closed Bugs: ${report.summary.closedBugs}`);
        console.log(`High Priority: ${report.summary.highPriorityBugs}`);
        console.log(`Critical Priority: ${report.summary.criticalBugs}`);
        console.log(`Recent (7 days): ${report.summary.recentBugs}\n`);

        // Display recent bugs
        if (report.details.recentBugs.length > 0) {
            console.log('=== RECENT BUGS ===');
            report.details.recentBugs.forEach((bug, index) => {
                console.log(`${index + 1}. ${bug.key}: ${bug.summary}`);
                console.log(`   Status: ${bug.status} | Priority: ${bug.priority} | Assignee: ${bug.assignee}`);
                console.log(`   Created: ${bug.created} | URL: ${bug.url}\n`);
            });
        }

        // Save report to file
        require('fs').writeFileSync('jira-bugs-report.json', JSON.stringify(report, null, 2));
        console.log('Report saved to jira-bugs-report.json');

    } catch (error) {
        console.error('Failed to generate report:', error.message);
    }
}

// Uncomment to run
// main();

module.exports = JiraBugsExtractor;