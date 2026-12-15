// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract TwoStepRegistry {
    struct Record {
        bytes32 digest;
        uint64 revision;
        bool active;
    }

    address public owner;
    address public pendingOwner;

    mapping(address => bool) public editors;
    mapping(bytes32 => Record) public records;

    event OwnershipProposed(address indexed candidate);
    event OwnershipAccepted(address indexed previousOwner, address indexed newOwner);
    event EditorUpdated(address indexed account, bool enabled);
    event RecordUpdated(bytes32 indexed key, uint64 revision, bool active);

    modifier onlyOwner() {
        require(msg.sender == owner, "Owner only");
        _;
    }

    modifier onlyEditorOrOwner() {
        require(msg.sender == owner || editors[msg.sender], "No write access");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function proposeOwner(address candidate) external onlyOwner {
        require(candidate != address(0), "Zero candidate");
        pendingOwner = candidate;
        emit OwnershipProposed(candidate);
    }

    function acceptOwnership() external {
        require(msg.sender == pendingOwner, "Pending owner only");

        address previousOwner = owner;
        owner = msg.sender;
        delete pendingOwner;

        emit OwnershipAccepted(previousOwner, msg.sender);
    }

    function setEditor(address account, bool enabled) external onlyOwner {
        require(account != address(0), "Zero editor");
        editors[account] = enabled;
        emit EditorUpdated(account, enabled);
    }

    function publish(bytes32 key, bytes32 digest) external onlyEditorOrOwner {
        require(digest != bytes32(0), "Empty digest");

        Record storage record = records[key];
        record.digest = digest;
        record.revision += 1;
        record.active = true;

        emit RecordUpdated(key, record.revision, true);
    }

    function archive(bytes32 key) external onlyEditorOrOwner {
        Record storage record = records[key];
        require(record.active, "Inactive record");

        record.active = false;
        record.revision += 1;

        emit RecordUpdated(key, record.revision, false);
    }
}