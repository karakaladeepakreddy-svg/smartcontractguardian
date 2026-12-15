// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract MilestoneTracker {
    struct Project {
        address manager;
        uint32 milestoneCount;
        uint32 completedCount;
        bool closed;
    }

    struct Milestone {
        bytes32 label;
        bool completed;
    }

    uint256 public nextProjectId = 1;
    mapping(uint256 => Project) public projects;
    mapping(uint256 => mapping(uint32 => Milestone)) public milestones;

    event ProjectCreated(uint256 indexed projectId, address indexed manager);
    event MilestoneAdded(uint256 indexed projectId, uint32 indexed index);
    event CompletionChanged(uint256 indexed projectId, uint32 indexed index, bool completed);
    event ProjectClosed(uint256 indexed projectId);

    modifier onlyOpenProjectManager(uint256 projectId) {
        Project storage project = projects[projectId];
        require(msg.sender == project.manager, "Manager only");
        require(!project.closed, "Project closed");
        _;
    }

    function createProject() external returns (uint256 projectId) {
        projectId = nextProjectId++;
        projects[projectId].manager = msg.sender;
        emit ProjectCreated(projectId, msg.sender);
    }

    function addMilestone(uint256 projectId, bytes32 label)
        external
        onlyOpenProjectManager(projectId)
    {
        require(label != bytes32(0), "Empty label");

        Project storage project = projects[projectId];
        uint32 index = project.milestoneCount++;
        milestones[projectId][index] = Milestone(label, false);

        emit MilestoneAdded(projectId, index);
    }

    function setCompleted(uint256 projectId, uint32 index, bool completed)
        external
        onlyOpenProjectManager(projectId)
    {
        Project storage project = projects[projectId];
        require(index < project.milestoneCount, "Unknown milestone");

        Milestone storage milestone = milestones[projectId][index];
        require(milestone.completed != completed, "Already in that state");

        milestone.completed = completed;
        if (completed) {
            project.completedCount += 1;
        } else {
            project.completedCount -= 1;
        }

        emit CompletionChanged(projectId, index, completed);
    }

    function closeProject(uint256 projectId)
        external
        onlyOpenProjectManager(projectId)
    {
        Project storage project = projects[projectId];
        require(project.milestoneCount > 0, "Empty project");
        require(project.completedCount == project.milestoneCount, "Work remains");

        project.closed = true;
        emit ProjectClosed(projectId);
    }
}